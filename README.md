# E-commerce Management System (StoreHub)

A single-store e-commerce management application built as a modular monolith with **Python**, **Django REST Framework**, **MySQL 8.0**, and **React (Vite)**.

It implements a full storefront and store administration workflow: hierarchical product catalogue, stock tracking with audit ledger, customer profiles and addresses, shopping carts, concurrency-safe transactional checkout (COD and PayPal Orders v2), order lifecycle management, and operational reporting.

## Project goals

- Build a maintainable Python backend using Django 5.2 and Django REST Framework.
- Design and document versioned REST APIs (`/api/v1/`) with OpenAPI 3 (`drf-spectacular`).
- Enforce relational integrity, row-level locking, and non-negative constraints on MySQL 8.0.
- Build a React storefront and role-gated store admin UI communicating over REST with in-memory JWT access tokens and `HttpOnly` refresh cookies.
- Verify critical workflows (permissions, stock rollbacks, concurrency, idempotency) with automated backend and frontend tests.

## Technology Stack

| Area | Technology |
|---|---|
| Backend | Python 3.12 (3.11+), Django 5.2 LTS, Django REST Framework 3.16 |
| Database | MySQL 8.0 (InnoDB, `utf8mb4`, `STRICT_TRANS_TABLES`) via `PyMySQL` + `cryptography` |
| Authentication | Custom email-login `User` model (`accounts.User`) and Simple JWT (`HttpOnly` refresh cookie rotation) |
| Payments | Cash on Delivery (`COD`), PayPal Standard, and PayPal Express Checkout (Orders v2 REST API + PayPal JS SDK) |
| API documentation | `drf-spectacular` (OpenAPI 3 + Swagger UI at `/api/docs/`) |
| Frontend | React 18, Vite 5, JavaScript (ES6+), React Router 6, CSS Modules |
| Testing | Backend: `pytest`, `pytest-django`, `coverage` (on MySQL 8.0); Frontend: Vitest, React Testing Library, ESLint |
| Runtime / CI | Docker, Docker Compose, Gunicorn, WhiteNoise, GitHub Actions |

Python dependencies are managed in the single canonical root file [requirements.txt](requirements.txt); frontend dependencies are in [frontend/package.json](frontend/package.json).

## Implemented Features

| Module | Status | Implementation & Evidence |
|---|---|---|
| **Accounts & Auth** | Implemented & Verified | Custom `email` user, registration, JWT login/refresh/logout cookie rotation & cookie validation (`apps/accounts/`, 6 tests) |
| **Customers** | Implemented & Verified | Customer profiles and delivery addresses with `404` cross-user isolation (`apps/customers/`, 3 tests) |
| **Catalog** | Implemented & Verified | 3-level category tree with cycle prevention, mega-menu API, `in_stock` public availability, Pillow image validation (`apps/catalog/`, 6 tests) |
| **Inventory** | Implemented & Verified | `InventoryRecord` (`>= 0` check constraint), concurrent lock serialization, and `StockMovement` ledger (`apps/inventory/`, 4 tests) |
| **Shopping Cart** | Implemented & Verified | `1:1` cart with `select_for_update()` cart locking, server-side subtotal calculation, stock checks (`apps/cart/`, 2 tests) |
| **Orders & Checkout** | Implemented & Verified | Atomic `select_for_update()` checkout, mandatory `Idempotency-Key`, item/address snapshots, PayPal amount/currency/race verification (`apps/orders/`, 13 tests) |
| **Operational Reports** | Implemented & Verified | Staff-only sales summary, order-status breakdown, and low-stock valuation (`apps/reports/`, 1 test) |
| **React Frontend** | Implemented & Verified | Department mega-menu, storefront, checkout, API timeouts, cart error/retry states, CMS pages, Admin UI (`frontend/`, 7 Vitest tests) |

## Verified Test Results

All tests below run against **MySQL 8.0** (backend) and **jsdom** (frontend), and are executed automatically in [.github/workflows/ci.yml](.github/workflows/ci.yml):

| Test Area | Result | Scope Covered |
|---|---|---|
| Health & Schema | Passed | `/api/v1/health/`, prod secret validation (`config/tests/`, 2 tests), `makemigrations --check --dry-run`, `spectacular --validate --fail-on-warn` |
| Backend Suite (`pytest`) | **37 passed** | Constraints, auth/cookie validation, category cycle prevention, stock/cart/idempotency concurrency (`ThreadPoolExecutor`), PayPal verification & compensation |
| Backend Coverage | **92%** | Measured via `coverage run -m pytest` across `backend/apps/` and `backend/config/` (`2482` statements) |
| Frontend Lint & Build | Passed | `eslint src` (0 errors), `vite build` production bundle |
| Frontend Tests (`vitest`) | **7 passed** | Catalog availability, auth & staff route guards, cart error/retry states, checkout payment methods & PayPal error handling, CMS pages |

## Repository Structure

```text
ecommerce-management-system/
├── backend/
│   ├── config/                # Split settings (base/local/test/prod), URLs, pagination, health check
│   ├── apps/                  # accounts, customers, catalog, inventory, cart, orders, reports
│   ├── Dockerfile
│   └── manage.py
├── frontend/
│   ├── public/                # BrandLogo favicon (logo.svg)
│   ├── src/                   # components, hooks, pages (storefront, CMS, admin), routes, services
│   └── package.json
├── docs/
│   ├── PROJECT_DOCUMENTATION.md
│   ├── architecture.md
│   ├── system-design.md
│   ├── api-guidelines.md
│   ├── testing-strategy.md
│   └── project-roadmap.md
├── .github/workflows/ci.yml
├── .env.example
├── .gitignore
├── docker-compose.yml
├── INSTALL.md
├── requirements.txt
└── README.md
```

## Getting Started

1. Follow the step-by-step [Installation & Site Settings Guide](INSTALL.md) to configure `.env`, MySQL 8.0, demo seed data (`seed_demo`), local servers (`http://localhost:5173/` and `http://127.0.0.1:8000/api/docs/`), and test commands.
2. Read [Project Documentation](docs/PROJECT_DOCUMENTATION.md), [Architecture](docs/architecture.md), [System Design](docs/system-design.md), and [API Guidelines](docs/api-guidelines.md) for system design and endpoint contracts.

## Documentation

| Document | Purpose |
|---|---|
| [Installation & Settings](INSTALL.md) | Complete clone, `.env`, MySQL, PayPal, dev workflow, and verification guide |
| [Project Documentation](docs/PROJECT_DOCUMENTATION.md) | Unified technical overview, workflows, schema constraints, API table, and CI reference |
| [Architecture](docs/architecture.md) | Modular monolith design, app dependency rules, and storage |
| [System Design](docs/system-design.md) | Workflows, financial calculations, constraints, and PayPal/COD checkout |
| [API Guidelines](docs/api-guidelines.md) | REST conventions and concrete request/response examples |
| [Testing Strategy](docs/testing-strategy.md) | Backend MySQL and frontend Vitest testing approach |
| [Project Roadmap](docs/project-roadmap.md) | Implementation milestones and completion checklist |
| [Contributing](CONTRIBUTING.md) | Branching, code quality, and contribution workflow |

## Security and Data

- Never commit secrets, `.env` files, access tokens, or real customer data.
- Passwords are hashed via Django's password framework; JWT access tokens live in React memory and rotating refresh tokens live in `HttpOnly` cookies.
- All authorization, price calculations, stock checks, and order transitions are enforced on the backend.
- Development and demo data (`seed_demo`) are 100% synthetic.

## License

No license has been selected yet. Add a `LICENSE` file only after choosing a license whose terms you understand and intend to use.
