# E-commerce Management System — Architecture

## 1. Purpose

This document describes the application architecture for the E-commerce Management System portfolio project.

The system provides core single-store e-commerce administration and shopping capabilities: product and category management, customer management, inventory tracking, shopping carts, order processing, and operational reporting.

The project is intended to demonstrate practical Python full-stack engineering skills. It is a learning and portfolio application, not a claim that the system is production-certified.

## 2. Technology stack

### Backend

- Python 3.11+
- Django 5.2 LTS
- Django REST Framework (DRF)
- Simple JWT (`djangorestframework-simplejwt`) for token-based authentication
- `django-filter` for API filtering
- `drf-spectacular` for OpenAPI 3 documentation
- `django-cors-headers` and `django-environ` for CORS and environment configuration

### Frontend

- React with Vite and JavaScript (ES6+)
- React Router for client-side routing and route guards
- Fetch API wrapped in a shared `services/` client with automatic token refresh
- CSS Modules for scoped, responsive styling
- Vitest and React Testing Library for component and integration tests

### Database and infrastructure

- MySQL 8.0 (`InnoDB`, `utf8mb4`, `STRICT_TRANS_TABLES`) via `PyMySQL` + `cryptography`
- Docker and Docker Compose
- Git and GitHub
- GitHub Actions for continuous integration
- Gunicorn and WhiteNoise for production serving

The React application manages its JavaScript packages in `frontend/package.json`. Python dependencies are managed in a single canonical file at the repository root: `requirements.txt`.

## 3. High-level architecture

```text
+-----------------------------+
|       React Frontend        |
| Admin UI / Customer UI      |
+--------------+--------------+
               |
               | HTTPS / JSON / REST
               v
+-----------------------------+
|       Django + DRF          |
|                             |
| URLs / Views / ViewSets     |
| Serializers / Permissions   |
| Authentication / Validation |
+--------------+--------------+
               |
               v
+-----------------------------+
|      Application Layer      |
|                             |
| Account & Customer Services |
| Catalog Services            |
| Inventory Services          |
| Cart and Order Services     |
| Reporting Services          |
+--------------+--------------+
               |
               v
+-----------------------------+
|         Django ORM          |
+--------------+--------------+
               |
               v
+-----------------------------+
|         MySQL 8.0           |
+-----------------------------+
```

The browser communicates with the backend through versioned REST APIs. Django REST Framework validates incoming data, enforces authentication and authorization, invokes explicit application/service logic, and uses the Django ORM to persist data in MySQL.

## 4. Backend application boundaries and dependency rules

The backend is structured as a modular monolith divided into Django apps by business capability under `backend/apps/`:

| Django app | Responsibility | Allowed dependencies |
|---|---|---|
| `accounts` | Custom user model (`email` login), JWT cookie/memory auth, roles & permissions | Django auth, Simple JWT |
| `customers` | Customer profiles and delivery addresses | `accounts` |
| `catalog` | 3-level category tree, products, brands, SKUs, and product images | Standalone (`Pillow`, `django-filter`) |
| `inventory` | Stock levels (`InventoryRecord`) and immutable `StockMovement` ledger | `accounts`, `catalog` |
| `cart` | `1:1` shopping carts and cart items with server-side totals | `accounts`, `catalog`, `inventory` |
| `orders` | Transactional checkout, COD & PayPal Orders v2, snapshots, status history | `accounts`, `customers`, `catalog`, `inventory`, `cart` |
| `reports` | Read-oriented sales, order, and inventory summaries | `accounts`, `inventory`, `orders` |

### Why a modular monolith (instead of microservices)?

- **Single-transaction consistency:** Checkout atomically validates the cart, locks `InventoryRecord` rows with `select_for_update()`, deducts stock, snapshots `OrderItem`s, and clears the cart inside one MySQL ACID transaction—without distributed sagas or eventual-consistency drift.
- **Operational simplicity:** One Django process, one MySQL 8.0 schema, and straightforward end-to-end integration testing.
- **Clear extraction boundaries:** Dependencies are strictly directional (`reports` -> `orders` -> `cart`/`inventory` -> `catalog`), avoiding circular imports and making future service extraction straightforward if scale requires it.

### Where business logic belongs

- **Views / ViewSets:** HTTP parsing, permission checks, status codes, and calling serializers or services.
- **Serializers:** Input schema validation and JSON representation.
- **Services (`services.py`, `paypal.py`):** Multi-step workflows, row-locking transactions (`transaction.atomic()`), stock calculations, and external PayPal API calls.

## 5. Target repository structure

```text
ecommerce-management-system/
├── backend/
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── local.py
│   │   │   ├── test.py
│   │   │   └── prod.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── accounts/
│   │   ├── catalog/
│   │   ├── inventory/
│   │   ├── customers/
│   │   ├── cart/
│   │   ├── orders/
│   │   └── reports/
│   ├── manage.py
│   └── pytest.ini
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── features/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── routes/
│   └── package.json
├── docs/
│   ├── PROJECT_DOCUMENTATION.md
│   ├── architecture.md
│   ├── system-design.md
│   ├── api-guidelines.md
│   ├── testing-strategy.md
│   └── project-roadmap.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── INSTALL.md
├── requirements.txt
└── README.md
```

This is the target structure; create app directories incrementally as each milestone is implemented.

## 6. API design conventions

- Use the versioned API prefix `/api/v1/`.
- Use resource-oriented URLs and standard HTTP methods.
- Return JSON responses (`snake_case` fields) with standard HTTP status codes.
- Validate all input through DRF serializers and database constraints.
- Apply `PageNumberPagination` to collection endpoints.
- Support whitelisted filtering, searching, and ordering via `django-filter`.
- Keep authentication and object/role permission checks explicit on every view.
- Generate and maintain an OpenAPI 3 schema with `drf-spectacular`.

Planned endpoint groups:

| Resource | Base path | Access scope |
|---|---|---|
| Authentication | `/api/v1/auth/` | Public (`register`, `token`, `refresh`, `logout`) and Authenticated (`me`) |
| Categories | `/api/v1/categories/` | Public read (active); Admin/Staff via `/api/v1/admin/categories/` |
| Products | `/api/v1/products/` | Public read (active); Admin/Staff via `/api/v1/admin/products/` |
| Inventory | `/api/v1/admin/inventory/` | Authorized staff / Admin |
| Customers | `/api/v1/customers/` | Customer (own profile/addresses); Staff read via `/api/v1/admin/customers/` |
| Cart | `/api/v1/cart/` | Authenticated customer (own cart only) |
| Orders | `/api/v1/orders/` | Customer (own checkout/history); Staff via `/api/v1/admin/orders/` |
| Reports | `/api/v1/admin/reports/` | Authorized staff / Admin |
| Health check | `/api/v1/health/` | Public (status & DB connectivity check) |

## 7. Frontend architecture and backend communication

Organize React code by feature under `frontend/src/`:

- `components/`: reusable UI primitives (`Layout`, `BrandLogo`, modals, loading/empty/error states)
- `features/`: feature-specific modules (`auth`, `catalog`, `cart`, `orders`, `admin`)
- `pages/`: route-level screens for storefront, CMS pages, checkout, and admin console
- `services/`: shared Fetch API client (`apiRequest`), token refresh handling, and endpoint functions
- `hooks/`: reusable React hooks (`useAuth`, pagination, async query helpers)
- `routes/`: public, customer-protected, and staff-protected route definitions

Frontend-to-backend communication conventions:

- All requests use JSON over REST (`/api/v1/*`), except product image uploads (`multipart/form-data`) and refresh/logout cookie flows.
- `apiRequest` attaches `Authorization: Bearer <access>` from React memory, handles automatic `401` single-retry refresh via `POST /api/v1/auth/refresh/` with `credentials: "include"`, and surfaces structured DRF errors cleanly in UI components.
- Vite proxies `/api` and `/media` to Django in local development; in production, a reverse proxy routes `/api/` and `/media/` to Django/storage and serves the built SPA assets.

## 8. Authentication vs. authorization, security, and file storage

- **Authentication vs. authorization:** Authentication identifies the caller using SimpleJWT Bearer tokens (plus `HttpOnly` rotating refresh cookies). Authorization enforces access per endpoint via DRF permission classes (`IsAuthenticated`, `IsOwnerOrStaff`, `IsStaffUser`) — UI route guards (`ProtectedRoute`, `StaffRoute`) are UX convenience only, never a security boundary.
- **Secrets and environment:** Read secrets and environment-specific settings from environment variables (`django-environ`). Never commit `.env` files, credentials, PayPal secrets, tokens, or real customer data.
- **Password & transport security:** Use Django's default password hashers, HTTPS in deployed environments, and narrow `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` (`CORS_ALLOW_CREDENTIALS = True`), and `CSRF_TRUSTED_ORIGINS`.
- **JWT storage and refresh strategy:** Keep short-lived JWT access tokens (e.g., 15 minutes) in React application memory (never `localStorage`), and store rotating refresh tokens in an `HttpOnly`, `SameSite=Lax` (or `Strict` when same-site) cookie set by the backend (`Secure` in production), with token blacklisting on logout.
- **Static and media file storage:** `ProductImage` uploads are validated for allowed MIME types, extensions, and maximum file size. Local development stores uploaded media under `MEDIA_ROOT` (`/media/`) and serves static assets via WhiteNoise/Django; production deployments serve built React + admin static files behind Nginx/CDN and offload `MEDIA_ROOT` to persistent shared storage or object storage (e.g., S3 via `django-storages`).
- Never log raw tokens, PayPal client secrets, or unmasked stack traces in API responses.

## 9. Deployment architecture

```mermaid
flowchart LR
    Browser["Browser (React SPA)"] --> Proxy["Reverse Proxy / CDN (HTTPS)"]
    Proxy -->|"Static SPA & /static/"| Static["Built Frontend Assets + WhiteNoise"]
    Proxy -->|"/api/*"| Gunicorn["Django + DRF (Gunicorn / WSGI)"]
    Proxy -->|"/media/*"| Storage["Media Storage (Local Volume / S3)"]
    Gunicorn --> MySQL[("MySQL 8.0 (InnoDB)")]
    Gunicorn -->|"Orders v2 HTTPS"| PayPal["PayPal REST API (Optional)"]
```

- Web tier runs stateless WSGI workers behind a reverse proxy terminating TLS.
- Database tier runs MySQL 8.0 InnoDB as the single transactional source of truth for inventory locks (`SELECT ... FOR UPDATE`), orders, and idempotency keys.

## 10. Testing strategy

- Unit-test business logic, `Decimal` totals, and state transitions.
- Test model constraints, defaults, and deletion behaviour.
- Test API endpoints, validation, pagination, filtering, and permission boundaries.
- Test transactional order placement, stock rollback on failure, PayPal initiation compensation, and concurrent checkout attempts directly against MySQL 8.0 InnoDB.
- Test React components, forms, route guards, and API error/loading states with Vitest and React Testing Library.
- Include regression tests for fixed defects and use synthetic test data only.

See [Testing Strategy](testing-strategy.md) for detailed test layers.

## 11. Design principles

1. Prefer readable, maintainable code over premature abstraction.
2. Keep business rules explicit and testable in service functions.
3. Enforce critical data integrity rules with MySQL 8.0 constraints (`UniqueConstraint`, `CheckConstraint`).
4. Use `transaction.atomic()` only around cohesive DB writes — never hold database locks across external PayPal HTTP calls.
5. Optimize queries (`select_related`, `prefetch_related`, indexes) after measuring behaviour.
6. Document significant design decisions in the Architecture Decision Log.
7. Build incrementally and keep the application runnable and tested after each milestone.

## 12. Scope boundaries

The current release implements a single-store management workflow supporting **Cash on Delivery (COD)** alongside **PayPal Standard** and **PayPal Express Checkout** via PayPal Orders v2 (plus local sandbox checkout fallback). Multi-vendor marketplaces, distributed services, multiple warehouses, OpenSearch/Elasticsearch infrastructure, and complex promotion/tax engines remain out of scope for the modular monolith baseline. Never collect or store raw payment-card details.
