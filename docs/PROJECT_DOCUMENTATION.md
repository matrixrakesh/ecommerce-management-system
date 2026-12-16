# StoreHub — E-Commerce Management System Project Documentation

Complete technical reference covering system architecture, domain modules, database schema and integrity constraints, transactional checkout and PayPal payment workflows, REST API endpoints, React SPA structure, security controls, local setup, testing, and CI/CD.

---

## 1. Executive Summary

**StoreHub** is a full-stack single-store E-Commerce Management System implemented as a **Django 5.2 + Django REST Framework** modular monolith backed by **MySQL 8.0 (InnoDB)** and a **React 18 + Vite** storefront and admin console.

### Core Capabilities
- **Authentication & RBAC:** Custom email-based `User` model (`AUTH_USER_MODEL`), SimpleJWT access tokens stored in React memory, rotating `HttpOnly` refresh cookies with logout blacklisting, and backend `IsStaffUser` enforcement.
- **Catalog & Hierarchy:** 3-level department/category tree (`Category`) with ancestor-cycle validation, mega-menu API (`/api/v1/categories/menu/`), `Product` catalog with search/brand/descendant filtering, validated Pillow image uploads (`ProductImage`), and `in_stock` boolean availability on public endpoints.
- **Inventory Ledger:** `1:1` `InventoryRecord` with `quantity_on_hand >= 0` MySQL `CHECK` constraint, `select_for_update()` row locking, and immutable `StockMovement` audit entries.
- **Shopping Cart & Atomic Checkout:** `1:1` per-customer `Cart`, locked cart updates (`Cart.objects.select_for_update()`), server-side `Decimal` pricing, mandatory `Idempotency-Key`, ordered `InventoryRecord` row locking, and immutable order item/shipping address snapshots.
- **Payment Workflows:** Cash on Delivery (**COD**), **PayPal Standard** (redirect approval), and **PayPal Express Checkout** (Orders v2 popup SDK) isolated outside database row locks with compensating cancellation/restocking and strict amount/currency/merchant/race verification.
- **Order Administration & Operational Reports:** Validated order status state machine (`OrderStatusHistory` audit log, automatic restocking on cancellation) and staff-only sales, status breakdown, and low-stock valuation reports.
- **Storefront & Admin Console (SPA):** BrandAlley-style department mega-menu, searchable/paginated catalog, clickable product cards, customer account/address book, checkout payment selector, static CMS info pages, and role-gated `/admin` portal.

---

## 2. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend Framework | Python 3.12, Django 5.2, Django REST Framework 3.16 | Modular domain apps, REST APIs, validation, permissions |
| Authentication | `djangorestframework-simplejwt` | Short-lived Bearer access tokens + rotating `HttpOnly` refresh cookies + token blacklist |
| OpenAPI / Docs | `drf-spectacular` | OpenAPI 3 schema (`/api/schema/`) and Swagger UI (`/api/docs/`) |
| Filtering | `django-filter` | Query parameter filtering, search, and ordering |
| Database | MySQL 8.0 (`PyMySQL`, `cryptography`, `utf8mb4`, `STRICT_TRANS_TABLES`) | ACID transactions, `SELECT ... FOR UPDATE`, `CheckConstraint` / `UniqueConstraint` |
| Media & Static | `Pillow`, `whitenoise` | Image upload verification and static asset serving |
| Frontend | React 18, React Router v6, Vite 5, CSS Modules | Customer storefront, checkout, and staff admin SPA |
| Frontend Testing | Vitest 2, React Testing Library, jsdom | Component, routing, auth guard, cart error, and checkout tests |
| Backend Testing | `pytest`, `pytest-django`, `coverage` | Model, API, concurrency (`ThreadPoolExecutor`), PayPal, and coverage verification |
| Containers & CI | Docker, Gunicorn, Docker Compose, GitHub Actions | Local MySQL/backend containers and automated lint/test/schema CI |

---

## 3. Repository Structure

```text
ecommerce-management-system/
├── backend/
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py          # Shared Django, DRF, SimpleJWT, PayPal, and secret validator logic
│   │   │   ├── local.py         # DEBUG=True development profile
│   │   │   ├── test.py          # Test settings (DEBUG=False, fast hasher)
│   │   │   └── prod.py          # Production HTTPS, WhiteNoise manifest, mandatory secret/DB check
│   │   ├── pagination.py        # StandardResultsPagination (PAGE_SIZE=20, max 100)
│   │   ├── urls.py              # Versioned /api/v1/* routes, /api/schema/, /api/docs/, /admin/
│   │   ├── views.py             # HealthCheckView (/api/v1/health/)
│   │   └── tests/test_health.py # Health endpoint + production secret validation tests
│   ├── apps/
│   │   ├── accounts/            # Custom User, JWT Obtain/Refresh/Logout/Me views, IsStaffUser
│   │   ├── customers/           # CustomerProfile (1:1), Address book (single default), admin read view
│   │   ├── catalog/             # Category, Product, ProductImage, filters, seed_demo command
│   │   ├── inventory/           # InventoryRecord, StockMovement, signals, adjust_stock() service
│   │   ├── cart/                # Cart, CartItem, locked cart add/update services, totals
│   │   ├── orders/              # Order, OrderItem, OrderStatusHistory, place_order, PayPal Orders v2
│   │   └── reports/             # Staff sales, status breakdown, and inventory valuation reports
│   ├── Dockerfile               # Production container running Gunicorn
│   └── manage.py
├── frontend/
│   ├── public/                  # Static assets (logo.svg)
│   ├── src/
│   │   ├── components/          # Layout, Footer, BrandLogo, PayPalExpressButtons, StateViews
│   │   ├── features/            # Feature-scoped helpers/CMS page content data
│   │   ├── hooks/               # AuthContext/useAuth, CartContext/useCart
│   │   ├── pages/               # Storefront, Cart, Checkout, PayPalReturn, Orders, Account, InfoPage
│   │   ├── pages/admin/         # AdminDashboardPage, AdminCatalogPage, AdminInventoryPage, AdminOrdersPage
│   │   ├── routes/              # RequireAuth and RequireStaff route guards
│   │   ├── services/            # apiClient.js (timeout + AbortController + auto-refresh) and API wrappers
│   │   ├── App.jsx              # Route table and context providers
│   │   └── App.test.jsx         # Vitest suite (7 tests)
│   ├── vite.config.js           # Dev proxy (/api and /media -> 127.0.0.1:8000) and Vitest config
│   └── package.json
├── docs/                        # Architecture, System Design, API Guidelines, Testing, Roadmap, This Doc
├── .github/workflows/ci.yml     # MySQL 8.0 backend checks/pytest + Node 20 frontend lint/test/build
├── docker-compose.yml           # MySQL 8.0 + Django backend services
├── INSTALL.md                   # Clean clone installation guide
├── README.md                    # Repository overview & verified metrics
└── .env.example                 # Environment template (no secrets committed)
```

---

## 4. Architecture & Module Responsibilities

### 4.1 System Context Diagram

```mermaid
flowchart LR
    Browser["Browser (React SPA)"] --> Proxy["Vite Dev Proxy / Production Reverse Proxy (HTTPS)"]
    Proxy -->|"Static SPA & /static/"| Static["Built Frontend Assets + WhiteNoise"]
    Proxy -->|"/api/*"| Gunicorn["Django + DRF (Gunicorn / WSGI)"]
    Proxy -->|"/media/*"| Storage["MEDIA_ROOT Local Volume / Object Storage"]
    Gunicorn --> MySQL[("MySQL 8.0 InnoDB")]
    Gunicorn -->|"Orders v2 HTTPS (outside DB locks)"| PayPal["PayPal REST API (Sandbox / Live)"]
```

### 4.2 Backend Application Boundaries

| App | Owns | Allowed Outbound Dependencies |
|---|---|---|
| `accounts` | `User`, auth/cookie endpoints, `IsStaffUser` | None |
| `customers` | `CustomerProfile`, `Address` | `accounts.User` |
| `catalog` | `Category`, `Product`, `ProductImage`, `seed_demo` | None (referenced by `inventory`) |
| `inventory` | `InventoryRecord`, `StockMovement`, `adjust_stock()` | `catalog.Product`, `accounts.User` |
| `cart` | `Cart`, `CartItem`, `add_item_to_cart()`, `update_cart_item_quantity()` | `accounts`, `catalog`, `inventory` |
| `orders` | `Order`, `OrderItem`, `OrderStatusHistory`, `paypal.py`, `place_order()` | `accounts`, `customers`, `catalog`, `inventory`, `cart` |
| `reports` | Sales, order-status, and low-stock aggregation queries | `orders`, `inventory` (read-only) |

Cross-domain state mutations are centralized inside service modules (`inventory/services.py`, `cart/services.py`, `orders/services.py`) and transport wrappers (`orders/paypal.py`) rather than Django views.

---

## 5. Data Model & Database Constraints

### 5.1 Core Entity Overview

```mermaid
erDiagram
    User ||--o| CustomerProfile : has
    User ||--o{ Address : owns
    User ||--o| Cart : owns
    User ||--o{ Order : places
    Category ||--o{ Category : parent_of
    Category ||--o{ Product : contains
    Product ||--o| InventoryRecord : tracks
    Product ||--o{ ProductImage : has
    InventoryRecord ||--o{ StockMovement : audits
    Cart ||--o{ CartItem : contains
    Product ||--o{ CartItem : referenced_in
    Order ||--o{ OrderItem : snapshots
    Order ||--o{ OrderStatusHistory : logs
```

### 5.2 Database Constraints (MySQL 8.0 InnoDB)

| Table / Model | Constraint | Enforcement |
|---|---|---|
| `accounts.User` | Unique normalized email (`email`) | `Unique` index |
| `catalog.Category` | Unique `slug`; ancestor chain loop check | `Unique` index + `clean()` / serializer validation |
| `catalog.Product` | Unique `sku`, unique `slug`, `price >= 0.00` | `Unique` + `CheckConstraint` (`catalog_product_price_gte_0`) |
| `inventory.InventoryRecord` | `1:1` `product`, `quantity_on_hand >= 0` | `OneToOne` + `CheckConstraint` (`inventory_quantity_on_hand_gte_0`) |
| `cart.CartItem` | One row per `(cart, product)`, `quantity >= 1` | `UniqueConstraint` (`unique_cart_product`) + `CheckConstraint` (`cart_item_quantity_gte_1`) |
| `orders.Order` | Unique `order_number`, unique `(user, idempotency_key)` | `Unique` + `UniqueConstraint` (`unique_order_user_idempotency`) |
| `orders.OrderItem` | `quantity >= 1` | `CheckConstraint` (`order_item_quantity_gte_1`) |

---

## 6. Key Transactional & Payment Workflows

### 6.1 Customer Checkout (`COD`)
1. Client supplies mandatory `Idempotency-Key` header (or `idempotency_key` body field; missing keys return `400 Bad Request`).
2. Inside `@transaction.atomic`, `place_order()` locks the customer's `User` row with `select_for_update()`, then checks for an existing `(user, idempotency_key)` order using `select_for_update()` (preventing MySQL `REPEATABLE READ` stale snapshot reads on concurrent retries).
3. Locks `Cart` and validates active products/categories, locks matching `InventoryRecord` rows ordered deterministically by `product_id` (deadlock prevention), verifies stock, creates `Order` + immutable `OrderItem` & `shipping_address_snapshot` + `OrderStatusHistory`, logs negative `StockMovement` entries, and clears cart items.
4. Any `InsufficientStockError` rolls back the entire transaction (`409 Conflict`). Duplicate `IntegrityError` races on `(user, idempotency_key)` inside a savepoint return the winning `Order` (`200 OK`).

### 6.2 PayPal Checkout (`PayPal Standard` & `PayPal Express Checkout`)

```mermaid
sequenceDiagram
    participant Client as React Frontend
    participant API as Django Orders API
    participant DB as MySQL 8.0 (InnoDB)
    participant PP as PayPal Orders v2 API

    Client->>API: POST /api/v1/orders/paypal/create/ (Idempotency-Key)
    API->>DB: TX1: place_order() [locks stock, creates PENDING order, commits]
    API->>PP: HTTP POST /v2/checkout/orders (OUTSIDE DB locks)
    alt PayPal create fails
        PP-->>API: Error / timeout
        API->>DB: Compensating TX: cancel_paypal_checkout() [restores stock]
        API-->>Client: 502 Bad Gateway
    else PayPal create succeeds
        PP-->>API: paypal_order_id + approve_url
        API->>DB: Save paypal_order_id
        API-->>Client: 201 Created (order, paypal_order_id, approve_url)
    end
    Client->>PP: Customer approves payment
    Client->>API: POST /api/v1/orders/paypal/capture/
    API->>DB: Verify order is PENDING & not cancelled
    API->>PP: HTTP POST /v2/checkout/orders/{id}/capture
    PP-->>API: COMPLETED capture payload
    API->>API: Verify order_id, amount, currency, merchant_id, custom/reference IDs
    API->>DB: TX2 (select_for_update): check not concurrently cancelled -> CONFIRMED/PAID
    API-->>Client: 200 OK (Order)
```

- **Capture verification rules (`_verify_paypal_capture_result`):** Validates matching `paypal_order_id`, `status == "COMPLETED"`, `currency_code == settings.PAYPAL_CURRENCY`, `Decimal(captured_amount) == order.total_amount`, `PAYPAL_MERCHANT_ID` (when configured), and `custom_id`/`reference_id` when present.
- **Race safety:** Both `complete_paypal_capture` and `cancel_paypal_checkout` lock the `Order` row with `select_for_update()`. If cancellation beats capture commit, capture raises `InvalidOrderTransitionError` (`409 Conflict`).

---

## 7. REST API Reference

Interactive Swagger UI is served at `/api/docs/` and the raw OpenAPI 3 specification at `/api/schema/`. Collections default to `PAGE_SIZE=20` (`max_page_size=100`).

### 7.1 Public & Customer Endpoints (`/api/v1/...`)

| Area | Method & Path | Auth | Notes |
|---|---|---|---|
| System | `GET /api/v1/health/` | Public | Returns `{"status":"ok","database":"ok"}` |
| Auth | `POST /api/v1/auth/register/` | Public | Registers customer + `CustomerProfile` |
| Auth | `POST /api/v1/auth/token/` | Public | Returns access token JSON + sets `HttpOnly` `refresh_token` cookie |
| Auth | `POST /api/v1/auth/token/refresh/` | Public (cookie) | Rotates refresh cookie and returns new access token (`401` clears invalid cookie) |
| Auth | `POST /api/v1/auth/logout/` | Public/Auth | Blacklists refresh token cookie and clears cookie (`204`) |
| Auth | `GET /api/v1/auth/me/` | Authenticated | Current user info |
| Catalog | `GET /api/v1/categories/`, `GET /api/v1/categories/menu/` | Public | Active categories (`menu/` returns nested tree) |
| Catalog | `GET /api/v1/products/`, `GET /api/v1/products/{id}/`, `GET /api/v1/products/brands/` | Public | Active products in active categories; exposes `in_stock` boolean (never internal stock count) |
| Customers | `GET, PATCH /api/v1/customers/me/` | Customer | Own `CustomerProfile` |
| Customers | `GET, POST, PATCH, DELETE /api/v1/customers/me/addresses/` | Customer | Own delivery addresses |
| Cart | `GET /api/v1/cart/`, `POST /api/v1/cart/items/`, `PATCH, DELETE /api/v1/cart/items/{item_id}/` | Customer | Locked per-cart writes with server-side totals & stock validation |
| Orders | `GET, POST /api/v1/orders/`, `GET /api/v1/orders/{id}/` | Customer | Own order history, detail, and COD checkout (requires `Idempotency-Key`) |
| PayPal | `GET /api/v1/orders/paypal/config/` | Public | Public `configured`, `client_id`, `mode`, `currency` (never exposes secret) |
| PayPal | `POST /api/v1/orders/paypal/create/`, `capture/`, `cancel/` | Customer | Initiate, capture/verify, or cancel + restock pending PayPal orders |

### 7.2 Staff Admin Endpoints (`/api/v1/admin/...`, require `is_staff=True`)

| Area | Path Prefix | Capabilities |
|---|---|---|
| Categories | `/api/v1/admin/categories/` | Full CRUD with cycle/self-parent rejection |
| Products | `/api/v1/admin/products/`, `.../products/{id}/images/` | Full CRUD, exact `quantity_on_hand` visibility, image upload & primary toggle |
| Inventory | `/api/v1/admin/inventory/`, `.../{product_id}/adjust/`, `.../{product_id}/movements/` | Stock levels, atomic adjustments, audit ledger |
| Orders | `/api/v1/admin/orders/`, `.../{id}/status/` | All customer orders, filtering (`status`, `payment_status`), transition state machine |
| Customers | `/api/v1/admin/customers/` | Read-only customer accounts + address counts |
| Reports | `/api/v1/admin/reports/sales/`, `orders/`, `inventory/` | Sales summary (by date range), status breakdown, low-stock & valuation summary |

---

## 8. Frontend Architecture (React SPA)

- **Routes (`frontend/src/App.jsx`):**
  - Storefront & public: `/`, `/products/:id`, `/info/:slug`, `/login`, `/register`
  - Customer-protected (`RequireAuth`): `/cart`, `/checkout`, `/checkout/paypal-return`, `/account`, `/orders`, `/orders/:id`
  - Staff-protected (`RequireStaff`): `/admin`, `/admin/catalog`, `/admin/inventory`, `/admin/orders`
- **API Client (`frontend/src/services/apiClient.js`):**
  - Keeps JWT access token strictly in memory (never `localStorage`).
  - Sends `credentials: "include"` for `HttpOnly` refresh cookies and deduplicates parallel refresh retries via `refreshPromise`.
  - Applies a default `15000ms` request timeout via `AbortController` (`ApiError` status `408` on timeout) and accepts external abort signals.
- **State Resilience (`useCart.jsx`, `useAuth.jsx`):**
  - `useCart` exposes `cartError` alongside `cart` and `loading` so `CartPage` displays a clear error banner + **Retry** button on API failure rather than misleadingly showing an empty cart.
  - `useAuth` separates normal unauthenticated `401` responses during `restoreSession()` from non-`401` backend/network failures (`sessionError`).

---

## 9. Configuration & Security Model

### 9.1 Environment Variables (`.env.example`)
- **Django Core:** `DJANGO_SETTINGS_MODULE` (`config.settings.local` or `config.settings.prod`), `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
- **MySQL 8.0:** `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- **CORS / Cookies:** `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `JWT_REFRESH_COOKIE_SECURE`, `JWT_REFRESH_COOKIE_SAMESITE`
- **PayPal:** `PAYPAL_MODE` (`sandbox` / `live`), `PAYPAL_CLIENT_ID`, `PAYPAL_CLIENT_SECRET`, `PAYPAL_CURRENCY` (default `USD`), `PAYPAL_MERCHANT_ID` (optional strict payee check), `FRONTEND_BASE_URL`

### 9.2 Production Validation (`config/settings/prod.py`)
`validate_production_settings()` fails application startup with `ImproperlyConfigured` if `config.settings.prod` is loaded with missing or development-placeholder `DJANGO_SECRET_KEY` or MySQL credentials (`DB_NAME`, `DB_USER`, `DB_HOST`, `DB_PASSWORD`). HTTPS redirect, `SECURE_HSTS_SECONDS=31536000`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `JWT_REFRESH_COOKIE_SECURE`, and WhiteNoise `CompressedManifestStaticFilesStorage` are enabled automatically in `prod.py`.

---

## 10. Local Installation, Seeding & Commands

Full clone instructions are also in [INSTALL.md](../INSTALL.md) and [Development Setup](development-setup.md).

### Quick Start
1. **Configure environment:** Copy `.env.example` to `.env` and `frontend/.env.example` to `frontend/.env`.
2. **Backend setup:**
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python backend/manage.py migrate
   .venv/bin/python backend/manage.py seed_demo   # Seeds departments, products, stock & demo accounts
   .venv/bin/python backend/manage.py runserver 127.0.0.1:8000
   ```
3. **Frontend setup:**
   ```bash
   cd frontend
   npm ci
   npm run dev -- --host --port 5173
   ```
4. **Optional Containers:** `docker compose up --build` starts `mysql:8.0` and Gunicorn backend on port `8000`.

---

## 11. Testing & Continuous Integration

CI ([.github/workflows/ci.yml](../.github/workflows/ci.yml)) runs automatically on pushes and pull requests to `main` and `master` against a live **MySQL 8.0** service container and **Node 20**.

### Verified Local Verification Commands & Metrics

| Check | Command | Observed Result |
|---|---|---|
| Django System & Migrations | `.venv/bin/python backend/manage.py check && .venv/bin/python backend/manage.py makemigrations --check --dry-run` | 0 issues, no pending migrations |
| OpenAPI Validation | `.venv/bin/python backend/manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yaml` | Passed |
| Backend Test Suite | `cd backend && ../.venv/bin/coverage run -m pytest` | **37 passed in 16.34s** (includes `ThreadPoolExecutor` concurrency tests for stock adjustment, cart add, last-unit checkout, and identical idempotency keys, plus category cycle prevention, PayPal verification/compensation, invalid cookie handling, and prod secret checks) |
| Backend Code Coverage | `cd backend && ../.venv/bin/coverage report --fail-under=85` | **92%** (`2482` statements, `210` missed) |
| Frontend Lint & Tests | `cd frontend && npm run lint && npm test` | ESLint 0 errors; Vitest **7 passed (7)** |
| Frontend Production Build | `cd frontend && npm run build` | Clean production bundle (`dist/`) |

---

## 12. Related Documentation

- [README.md](../README.md) — Quick overview and verified metrics
- [INSTALL.md](../INSTALL.md) — Clean system installation walkthrough
- [Architecture](architecture.md) — Boundaries, deployment diagram, security & storage architecture
- [System Design](system-design.md) — Transactions, PayPal flow, schema constraints, and ADRs
- [API Guidelines](api-guidelines.md) — Conventions, idempotency, pagination, and concrete JSON error/success examples
- [Testing Strategy](testing-strategy.md) — Test layers and MySQL 8.0 InnoDB concurrency strategy
- [Project Roadmap](project-roadmap.md) — Milestone tracking and scope control
