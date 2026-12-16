# Project Roadmap

This roadmap breaks the project into sequential, verifiable milestones. Checkboxes must be marked complete only after the corresponding code and tests are implemented and verified.

## Milestone 0 — Repository and environment

- [x] Add `.gitignore`, `.env.example`, and `docker-compose.yml` (MySQL 8.0 + backend).
- [x] Verify root `requirements.txt` installs cleanly in `.venv` (including `PyMySQL` + `cryptography`).
- [x] Initialize Django project (`backend/config/` with split settings, `PyMySQL` shim, and `django-environ`).
- [x] Connect MySQL 8.0 (`utf8mb4`, `STRICT_TRANS_TABLES`), configure `drf-spectacular` and `pytest`, and add `GET /api/v1/health/`.
- [x] Confirm migrations, development server, and baseline `pytest` run cleanly.

**Completion evidence:** a clean clone can be configured locally by following [Development Setup](development-setup.md) and passes `GET /api/v1/health/`.

## Milestone 1 — Accounts and customers

*(Implemented before Catalog migrations so the custom `User` model is established from the initial migration.)*

- [x] Create `accounts` and `customers` Django apps.
- [x] Define custom email-based `User` model (`AUTH_USER_MODEL`) and staff roles/groups.
- [x] Implement customer registration, login, `HttpOnly` cookie refresh, logout blacklisting, and `/auth/me/`.
- [x] Implement `CustomerProfile` and `Address` models with ownership enforcement.
- [x] Add model, auth, and object-level permission tests (`401`/`403`/`404`).

**Completion evidence:** customers manage only their own profile/addresses; JWT refresh/logout works; staff access is backend-enforced.

## Milestone 2 — Product catalog

- [x] Create the `catalog` Django app.
- [x] Define `Category`, `Product`, and `ProductImage` models with unique SKU/slug and `price >= 0` constraints.
- [x] Apply migrations and register models in Django Admin.
- [x] Implement public active-only category and product list/detail endpoints with pagination, search, and filtering.
- [x] Implement staff-protected admin CRUD endpoints and image upload validation.
- [x] Add model, visibility, filter, and permission tests.

**Completion evidence:** tested catalogue CRUD and public read APIs with OpenAPI schema documentation.

## Milestone 3 — Inventory

- [x] Create the `inventory` Django app.
- [x] Define `InventoryRecord` (`quantity_on_hand >= 0`) and immutable `StockMovement` models.
- [x] Implement transactional stock adjustment service functions and staff endpoints.
- [x] Add validation rejecting negative resulting stock and non-staff adjustments.
- [x] Add unit, model, and API tests for stock adjustments and movement history.

**Completion evidence:** all stock changes are atomic, auditable via `StockMovement`, and protected by backend rules.

## Milestone 4 — Cart and checkout

- [x] Create `cart` and `orders` Django apps.
- [x] Define `Cart` (`1:1` per customer), `CartItem`, `Order`, `OrderItem` (immutable snapshots), and `OrderStatusHistory` models.
- [x] Implement cart endpoints (`GET/POST/PATCH/DELETE`) with server-side price calculations, locked concurrent updates, and stock checks.
- [x] Implement atomic checkout service (`transaction.atomic()` + `select_for_update()` + mandatory `Idempotency-Key` + immediate stock deduction) and PayPal Orders v2 checkout/capture/cancel flow outside DB locks.
- [x] Add workflow and concurrency tests (insufficient stock rollback, concurrent cart additions, concurrent identical idempotency keys, PayPal capture verification & failure compensation, competing checkouts).

**Completion evidence:** checkout creates consistent order snapshots and inventory movements, handles concurrent retries cleanly, and rolls back cleanly on any failure.

## Milestone 5 — Order administration and reports

- [x] Implement customer order history (`GET /orders/`) and detail (`GET /orders/{id}/`) endpoints.
- [x] Implement staff order list (`GET /admin/orders/`) and validated status transition endpoint (`PATCH /admin/orders/{id}/status/`).
- [x] Record every transition in `OrderStatusHistory` and restore stock when a pre-shipment order is cancelled.
- [x] Create the `reports` app with staff-only sales, order-status, and low-stock inventory summary endpoints.
- [x] Add transition state-machine, cancellation restock, and permission boundary tests.

**Completion evidence:** customer and staff order workflows and operational reports are verified end-to-end.

## Milestone 6 — React frontend

- [x] Initialize React app in `frontend/` using Vite, React Router, CSS Modules, and Vitest + React Testing Library.
- [x] Build shared Fetch API client (`services/`) with in-memory access token and automatic `HttpOnly` refresh handling.
- [x] Build storefront pages: product listing/search/filter, product detail, cart, checkout, auth, profile/addresses, and order history.
- [x] Build role-gated admin pages: categories, products, inventory adjustments/movements, order management, and reports dashboard.
- [x] Ensure loading, empty, validation, and error states across all views and add Vitest component/route tests.

**Completion evidence:** full customer shopping and admin management workflows operate end-to-end through the React UI.

## Milestone 7 — Quality, CI, and deployment

- [x] Review production security settings (`DEBUG=False`, HTTPS cookie flags, `ALLOWED_HOSTS`, CORS, upload limits, structured logging).
- [x] Finalize `Dockerfile` / `docker-compose.yml` with Gunicorn and WhiteNoise.
- [x] Add GitHub Actions CI workflow running backend `pytest` + coverage and frontend lint, Vitest, and production build.
- [ ] Deploy a demo environment using synthetic seed data. *(Local `seed_demo` management command implemented and verified; external hosting deployment not run in this environment.)*
- [x] Perform final documentation and README review.

**Completion evidence:** automated CI checks pass and a reproducible Docker/demo deployment is documented.

## Scope control

Keep the release focused on a single store with COD and optional PayPal Orders v2 checkout. Defer multi-vendor support, multiple warehouses, OpenSearch/Elasticsearch engines, and microservices while strengthening operational hardening.
