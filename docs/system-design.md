# E-commerce Management System — System Design

## 1. Overview

This document describes the system design for a single-store e-commerce management application.

The system supports two primary user experiences:

- **Store administration:** manage categories, products, stock levels, customers, orders, and operational reports.
- **Customer shopping:** browse active products, manage a shopping cart, place orders, and track order status.

The application is designed as a modular monolithic Django backend with a React frontend and MySQL 8.0 database (InnoDB). A modular monolith keeps development, transactional consistency, testing, and deployment straightforward while maintaining clear domain boundaries.

## 2. Goals and non-goals

### Goals

- Provide secure authentication and role-based access control.
- Manage product catalogue and categories.
- Track stock quantities and an auditable stock movement ledger.
- Support customer profiles and delivery addresses.
- Allow customers to manage a cart and place orders atomically.
- Allow administrators and authorized staff to process and update orders.
- Provide basic operational sales, order, and inventory reports.
- Demonstrate clean API design, automated testing, deployment readiness, and maintainable code.

### Non-goals for the first release

- Multi-vendor marketplace.
- Real payment-card processing.
- Multiple warehouses and complex fulfilment routing.
- Distributed microservices.
- Real-time inventory streaming.
- Advanced recommendation or personalization engine.

## 3. Actors and permissions

| Actor | Main capabilities |
|---|---|
| Anonymous visitor | Browse active categories and active products; register or sign in |
| Customer | Manage own profile and delivery addresses; manage own cart; place orders; view own order history and details |
| Store administrator | Full management of categories, products, inventory, customers, orders, staff permissions, and reports |
| Staff user | Perform explicitly granted operational tasks (e.g., inventory adjustment or order status updates via Django groups/permissions) |

Authorization must be enforced by the backend on every protected operation. A user must never be able to access or mutate another customer's cart, address, or order by altering an identifier in a request.

Use Django's permission system (groups/permissions and `is_staff` / `is_superuser` flags) alongside explicit DRF permission classes—never trust a role flag supplied by the client.

## 4. Core functional workflows

### 4.1 Product management

1. An administrator or authorized staff member creates or updates a category.
2. An administrator creates a product with a unique SKU, category, name, description, decimal price, and `is_active` flag.
3. The backend validates required fields, uniqueness, and non-negative price rules.
4. An `InventoryRecord` is initialized for the product (defaulting to `0` if not supplied).
5. The product becomes visible on public catalogue endpoints only when both the product and its category are active (`is_active=True`).

### 4.2 Cart management

1. An authenticated customer adds an active product to their active cart (creating an active cart if none exists).
2. The backend checks that the product and its category are active, `quantity >= 1`, and requested quantity does not exceed available stock.
3. The cart item is created or its quantity is updated.
4. The backend calculates item subtotals and the cart total using current database prices; frontend-supplied prices or totals are ignored.

### 4.3 Order placement (checkout)

**Selected Stock Policy:** Immediate deduction at order placement. Stock is deducted from `InventoryRecord.quantity_on_hand` inside the checkout transaction rather than held in a separate reservation bucket. Cancelled pre-shipment orders restore stock via a compensating `StockMovement`.

Checkout flow:

1. The customer selects one of their saved delivery addresses (and provides an idempotency key) and submits checkout.
2. If an order already exists for that customer and `idempotency_key`, the backend returns the existing order safely without duplicating charges or stock deductions.
3. The backend validates that the cart is non-empty, the address belongs to the customer, and all items are active.
4. Inside `transaction.atomic()`:
   - Lock the relevant `InventoryRecord` rows with `select_for_update()` ordered by `product_id` (to avoid deadlocks).
   - Re-verify `quantity_on_hand >= requested_quantity` for every cart item; if any check fails, roll back the entire transaction and return `409 Conflict` (or `400 Bad Request` with clear item detail).
   - Deduct `quantity_on_hand` and create a negative `StockMovement` (`reason="order_placed"`) per item.
   - Create the `Order` with server-calculated totals, an address snapshot, initial status `pending`, and simulated `payment_status` (e.g., `paid` for simulated immediate confirmation or `pending`).
   - Create immutable `OrderItem` snapshots (`product`, `sku_snapshot`, `name_snapshot`, `unit_price`, `quantity`, `line_total`).
   - Record the initial `OrderStatusHistory` entry.
   - Clear the customer's `CartItem` rows (since the `Order` and `OrderItem` snapshots preserve the full purchase record).
5. Commit the transaction.

### 4.4 Order administration and status lifecycle

Allowed order status transitions:

```text
pending ──> confirmed ──> processing ──> shipped ──> delivered
   │            │             │
   └────────────┴─────────────┴──> cancelled (restores stock via StockMovement)
```

1. Authorized staff/admin lists and inspects orders.
2. Staff submits a status update (`PATCH /api/v1/admin/orders/{id}/status/`).
3. The backend validates the transition against the allowed transition map (`400` or `409` on invalid transitions such as `delivered -> cancelled` or `shipped -> pending`).
4. Inside `transaction.atomic()`, the order status updates, `OrderStatusHistory` records `old_status`, `new_status`, `changed_by`, and `changed_at`, and if transitioning to `cancelled`, stock is restored with `StockMovement(reason="order_cancelled")`.
5. The customer views the updated status and history on their order detail page.

## 5. Logical data model

### Entity relationships

```text
User (custom email-login user)
 ├── 1:1 CustomerProfile
 ├── 1:M Address
 ├── 1:M Order
 └── 1:1 Cart (one persistent shopping cart per customer; items cleared on checkout)

Category
 └── 1:M Product

Product
 ├── M:1 Category (single primary category in v1)
 ├── 1:M ProductImage
 ├── 1:1 InventoryRecord
 └── 1:M OrderItem

Cart
 └── 1:M CartItem (unique per cart + product)
       └── M:1 Product

Order
 ├── M:1 Customer (User)
 ├── 1:M OrderItem
 └── 1:M OrderStatusHistory

InventoryRecord
 └── 1:M StockMovement
```

### Core entities

| Entity | Key attributes & constraints |
|---|---|
| `User` | `id`, `email` (unique, `USERNAME_FIELD`), `password` (hashed), `is_active`, `is_staff`, `date_joined` |
| `CustomerProfile` | `user_id` (unique FK), `full_name`, `phone`, `created_at`, `updated_at` |
| `Address` | `id`, `user_id` (FK), `label`, `recipient_name`, `line1`, `line2`, `city`, `state`, `postal_code`, `country`, `is_default` |
| `Category` | `id`, `name`, `slug` (unique), `description`, `is_active` |
| `Product` | `id`, `category_id` (FK, `PROTECT`), `sku` (unique), `name`, `slug` (unique), `description`, `price` (`DecimalField >= 0`), `is_active`, `created_at`, `updated_at` |
| `ProductImage` | `id`, `product_id` (FK), `image`, `alt_text`, `is_primary`, `sort_order` |
| `InventoryRecord` | `id`, `product_id` (1:1), `quantity_on_hand` (`IntegerField >= 0`), `updated_at` |
| `StockMovement` | `id`, `inventory_id` (FK), `quantity_delta` (non-zero integer), `reason` (`restock`, `adjustment`, `order_placed`, `order_cancelled`), `reference`, `created_by`, `created_at` |
| `Cart` | `id`, `user_id` (`OneToOneField`, unique per customer), `updated_at` |
| `CartItem` | `id`, `cart_id` (FK), `product_id` (FK), `quantity` (`PositiveIntegerField >= 1`), unique `(cart_id, product_id)` |
| `Order` | `id`, `order_number` (unique), `user_id` (FK), `status`, `payment_status`, `subtotal`, `total_amount`, `shipping_address_snapshot` (JSON/text), `idempotency_key` (unique per user), `created_at` |
| `OrderItem` | `id`, `order_id` (FK), `product_id` (FK, `SET_NULL` or `PROTECT`), `sku_snapshot`, `name_snapshot`, `unit_price`, `quantity`, `line_total` |
| `OrderStatusHistory` | `id`, `order_id` (FK), `old_status`, `new_status`, `changed_by` (FK), `note`, `changed_at` |

Use `DecimalField(max_digits=10, decimal_places=2)` for monetary values—never floating-point fields. Add database `CheckConstraint`s for non-negative prices, `quantity_on_hand >= 0`, and `CartItem.quantity >= 1`.

## 6. API outline

All endpoints use the `/api/v1/` prefix.

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `GET` | `/health/` | Service and database health check | Public |
| `POST` | `/auth/register/` | Register a customer account | Public |
| `POST` | `/auth/token/` | Obtain access token (body) + refresh cookie | Public |
| `POST` | `/auth/token/refresh/` | Rotate refresh cookie and issue new access token | Valid refresh cookie |
| `POST` | `/auth/logout/` | Blacklist refresh token and clear refresh cookie | Authenticated |
| `GET` | `/auth/me/` | Get current user details and role flags | Authenticated |
| `GET` | `/categories/` | List active categories | Public |
| `GET` | `/products/` | List/search/filter active products | Public |
| `GET` | `/products/{id}/` | Retrieve active product detail | Public |
| `GET/POST/PATCH/DELETE` | `/admin/categories/` & `/admin/categories/{id}/` | Manage categories | Admin / authorized staff |
| `GET/POST/PATCH/DELETE` | `/admin/products/` & `/admin/products/{id}/` | Manage products & images | Admin / authorized staff |
| `GET` | `/admin/inventory/` | List inventory levels | Admin / authorized staff |
| `POST` | `/admin/inventory/{product_id}/adjust/` | Adjust stock & log movement | Admin / authorized staff |
| `GET` | `/admin/inventory/{product_id}/movements/` | View stock movement history | Admin / authorized staff |
| `GET/PATCH` | `/customers/me/` | View/update own profile | Customer |
| `GET/POST/PATCH/DELETE` | `/customers/me/addresses/` & `/{id}/` | Manage own delivery addresses | Customer (owner) |
| `GET` | `/admin/customers/` | List customer profiles | Admin / authorized staff |
| `GET` | `/cart/` | View own active cart & computed totals | Customer |
| `POST` | `/cart/items/` | Add product to cart | Customer |
| `PATCH` | `/cart/items/{id}/` | Update cart item quantity | Cart owner |
| `DELETE` | `/cart/items/{id}/` | Remove cart item | Cart owner |
| `POST` | `/orders/` | Place order from active cart | Customer |
| `GET` | `/orders/` | List own orders | Customer |
| `GET` | `/orders/{id}/` | View own order detail & status history | Order owner or staff |
| `GET` | `/admin/orders/` | List/filter all orders | Admin / authorized staff |
| `PATCH` | `/admin/orders/{id}/status/` | Transition order status | Admin / authorized staff |
| `GET` | `/admin/reports/sales/` | Sales summary by date range | Admin / authorized staff |
| `GET` | `/admin/reports/orders/` | Order count/value breakdown by status | Admin / authorized staff |
| `GET` | `/admin/reports/inventory/` | Low-stock & stock valuation summary | Admin / authorized staff |

See [API Guidelines](api-guidelines.md) for status codes, pagination, error shapes, and OpenAPI schema rules.

## 7. Consistency, transactions, and concurrency

Order placement and stock adjustments are concurrency-sensitive because two customers may attempt to buy the last available unit simultaneously.

- Perform all stock checks on the server inside `transaction.atomic()`.
- Lock `InventoryRecord` rows using `select_for_update()` ordered consistently by `product_id` to prevent deadlocks.
- Re-check `quantity_on_hand` after acquiring row locks.
- Enforce `quantity_on_hand >= 0` with a MySQL 8.0 `CheckConstraint` (`InnoDB`).
- Record every stock change as an immutable `StockMovement` row.
- Protect `POST /api/v1/orders/` against duplicate submissions using a client-supplied `idempotency_key` stored with a unique `(user, idempotency_key)` constraint.

## 8. Non-functional requirements

### Security

- Hash passwords using Django's built-in password hashers.
- Enforce object-level ownership checks for profiles, addresses, carts, and orders.
- Store short-lived JWT access tokens in memory and rotating refresh tokens in `HttpOnly` cookies.
- Use HTTPS in production and keep secrets outside source control.
- Validate uploaded images (MIME type, extension, size limit).
- Configure CORS, CSRF, `ALLOWED_HOSTS`, and cookie flags explicitly per environment.
- Never log passwords, tokens, or sensitive personal data.

### Performance

- Paginate product, customer, inventory, and order collections.
- Add database indexes on `Product.sku`, `Product.slug`, `Product.is_active`, `Order.status`, `Order.created_at`, and foreign keys.
- Use `select_related()` and `prefetch_related()` to prevent N+1 queries.
- Measure slow queries before adding caching; cache only with explicit invalidation.

### Reliability and maintainability

- Maintain automated tests across models, services, APIs, concurrency, and React components.
- Emit structured application logs with request context (excluding PII/secrets).
- Expose `GET /api/v1/health/` verifying application and MySQL readiness.
- Keep all Django migrations under version control.
- Back up MySQL databases in any non-ephemeral environment.

### Accessibility and usability

- Provide clear inline form validation and server error mapping.
- Support keyboard navigation and semantic HTML landmarks/labels.
- Include explicit loading, empty, and error states across every view.
- Ensure responsive layout across desktop and mobile viewports.

## 9. Deployment view

```text
Browser
   |
   | HTTPS
   v
Reverse Proxy / Web Server
   |                         |
   v                         v
React Static Assets      Django + Gunicorn (+ WhiteNoise)
                              |
                              v
                         MySQL 8.0
```

For local development, Docker Compose or a local MySQL 8.0 instance can run the database alongside Django and the Vite dev server. In production, serve built React static assets through a web server/CDN and route `/api/` traffic to Django + Gunicorn.

## 10. Observability and operations

For the portfolio release:

- Log application errors and unexpected exceptions with request method, path, and user ID (never secrets or PII).
- Maintain an auditable trail of `StockMovement` and `OrderStatusHistory` records.
- Expose `GET /api/v1/health/` for container and uptime checks.
- Return safe, structured JSON error responses in production (`DEBUG=False`); never expose stack traces.
- Document database migrations, superuser creation, and seed data commands in [Development Setup](development-setup.md).

## 11. Testing plan

| Test layer | Examples |
|---|---|
| Unit tests | Price/subtotal calculations, stock delta validation, allowed order-status transitions |
| Model tests | `CheckConstraint` (`price >= 0`, `quantity_on_hand >= 0`), unique SKUs, `1:1` cart constraint |
| API tests | Status codes, serialization, auth, role/object-level permissions (`401`/`403`/`404`), pagination, filtering |
| Workflow tests | Category/product creation -> restock -> cart -> atomic checkout -> status transition -> cancel & restock |
| Concurrency tests | Two concurrent checkouts competing for the last unit in stock; idempotent duplicate checkout requests |
| Frontend tests | Component rendering, form validation, route guards, loading/empty/error states |

## 12. Delivery milestones

1. **Milestone 0:** Repository files, `.env.example`, Docker Compose, Django project + MySQL 8.0 + `/health/`.
2. **Milestone 1:** Custom `User`, JWT auth (`accounts`), customer profiles & addresses (`customers`).
3. **Milestone 2:** Categories, products, images (`catalog`) + admin/public APIs.
4. **Milestone 3:** Inventory tracking & movement ledger (`inventory`).
5. **Milestone 4:** Cart & atomic transactional checkout (`cart`, `orders`).
6. **Milestone 5:** Order administration, status history, and reporting (`orders`, `reports`).
7. **Milestone 6:** React frontend (`frontend/`) covering storefront and admin flows + Vitest tests.
8. **Milestone 7:** Security hardening, CI pipeline (GitHub Actions), Docker/demo deployment, and final documentation review.

See [Project Roadmap](project-roadmap.md) for the live checklist.

## 13. Future enhancements

Only after the core application is stable, consider:

- Payment gateway sandbox integration (e.g., Stripe test mode).
- Asynchronous email notifications (Celery/worker queue).
- Product reviews and ratings.
- Redis caching for read-heavy catalogue queries.
- Full-text / dedicated search service integration.
- AI-powered product support or document-based customer assistance.

## 14. Architecture decision log

| Decision | Choice | Rationale |
|---|---|---|
| Application architecture | Modular monolith (Django apps under `backend/apps/`) | Keeps transactions (`transaction.atomic()`), testing, and deployment simple while enforcing clean module boundaries |
| Database | MySQL 8.0 (InnoDB, `utf8mb4`, `STRICT_TRANS_TABLES`) | Installed locally (`8.0.46`), enforces `CheckConstraint`s (8.0.16+), supports `JSONField` and `select_for_update()` row locking; uses `1:1 Cart` per customer to avoid partial-index differences |
| Custom User model | Email-based `AbstractUser` (`USERNAME_FIELD = "email"`) | Matches modern e-commerce UX and avoids later migration issues by defining it in Milestone 1 |
| Product–Category cardinality | Single `ForeignKey` (`M:1`) in v1 | Simplifies navigation, filtering, and admin forms; can expand to `M2M` later if needed |
| Checkout stock policy | Immediate deduction at order placement | Single source of truth (`quantity_on_hand`), atomic rollback on failure, and stock restoration on pre-shipment cancellation |
| JWT storage & refresh | Short-lived access token in React memory + `HttpOnly` refresh cookie | Prevents XSS exfiltration of long-lived tokens from `localStorage` |
| Python dependency manifest | Single root `requirements.txt` | Eliminates drift between duplicated dependency files |
