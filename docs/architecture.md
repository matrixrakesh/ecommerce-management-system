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

## 4. Backend application boundaries

The backend is structured as a modular monolith divided into Django apps by business capability under `backend/apps/`:

| Django app | Responsibility |
|---|---|
| `accounts` | Custom user model (`email` login), authentication, JWT lifecycle, roles, and permissions |
| `catalog` | Categories, products, SKUs, and product images |
| `inventory` | Stock levels (`InventoryRecord`) and immutable stock movement records (`StockMovement`) |
| `customers` | Customer profiles and delivery addresses |
| `cart` | Shopping carts and cart items with server-side totals |
| `orders` | Transactional checkout, orders, immutable order-item snapshots, and status history |
| `reports` | Read-oriented sales, order, and inventory summaries |

Keep each app focused. Put multi-step or cross-model business rules in dedicated service functions (e.g., `services.py`) rather than crowding views or creating premature abstractions.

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
│   ├── architecture.md
│   ├── system-design.md
│   ├── development-setup.md
│   ├── api-guidelines.md
│   ├── testing-strategy.md
│   └── project-roadmap.md
├── .env.example
├── .gitignore
├── docker-compose.yml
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

## 7. Frontend architecture

Organize React code by feature under `frontend/src/`:

- `components/`: reusable UI primitives (buttons, modals, form inputs, loading/empty/error states)
- `features/`: feature-specific components and state (`auth`, `catalog`, `cart`, `orders`, `admin`)
- `pages/`: route-level screens for storefront and admin console
- `services/`: shared Fetch API client, token refresh handling, and endpoint functions
- `hooks/`: reusable React hooks (`useAuth`, pagination, async query helpers)
- `routes/`: public, customer-protected, and staff-protected route definitions

Keep API calls out of presentation components. Always render explicit loading, empty, success, and error states.

## 8. Security principles

- Read secrets and environment-specific settings from environment variables (`django-environ`).
- Never commit `.env` files, credentials, tokens, or real customer data.
- Use Django password hashing; never store plain-text passwords.
- Enforce permissions on the backend. Hiding a frontend button or route guard is UX only, not authorization.
- **JWT storage and refresh strategy:** Keep short-lived JWT access tokens (e.g., 15 minutes) in React application memory (never `localStorage`), and store rotating refresh tokens in an `HttpOnly`, `SameSite=Lax` (or `Strict` when same-site) cookie set by the backend (`Secure` in production), with token blacklisting on logout.
- Use HTTPS in deployed environments.
- Configure `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` (with `CORS_ALLOW_CREDENTIALS = True` for refresh cookies), and `CSRF_TRUSTED_ORIGINS` narrowly.
- Validate uploaded product images for allowed MIME types, extensions, and maximum file size.
- Avoid exposing sensitive customer information, tokens, or stack traces in logs or API responses.

## 9. Testing strategy

- Unit-test business logic, calculations, and state transitions.
- Test model constraints, defaults, and deletion behaviour.
- Test API endpoints, validation, pagination, filtering, and permission boundaries.
- Test transactional order placement, stock rollback on failure, and concurrent checkout attempts.
- Test React components, forms, route guards, and API error/loading states with Vitest and React Testing Library.
- Include regression tests for fixed defects and use synthetic test data only.

See [Testing Strategy](testing-strategy.md) for detailed test layers.

## 10. Design principles

1. Prefer readable, maintainable code over premature abstraction.
2. Keep business rules explicit and testable in service functions.
3. Enforce critical data integrity rules with MySQL 8.0 constraints (`UniqueConstraint`, `CheckConstraint`).
4. Use `transaction.atomic()` for multi-step operations that must succeed or fail together.
5. Optimize queries (`select_related`, `prefetch_related`, indexes) after measuring behaviour.
6. Document significant design decisions in the Architecture Decision Log.
7. Build incrementally and keep the application runnable and tested after each milestone.

## 11. Scope boundaries

The first release focuses on a single-store management workflow. Multi-vendor marketplaces, real payment gateway integration, distributed services, multiple warehouses, advanced search infrastructure, and complex promotion engines are out of scope until the core application is complete.

Payment handling in the initial version uses a simulated payment status (`pending` / `paid` / `failed`). Never collect or store real payment-card details.
