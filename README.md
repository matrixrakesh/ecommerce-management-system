# E-commerce Management System

A learning and portfolio project for building a single-store e-commerce management application with **Django REST Framework**, **MySQL 8.0**, and **React**.

The application is planned as a modular monolith. It will cover product catalogue management, inventory, customers, shopping carts, orders, and basic reporting.

> **Project status:** Core backend (Django REST Framework + MySQL 8.0) and React (Vite) frontend are implemented and locally tested with synthetic data; external cloud deployment remains optional.

## Project goals

- Build a maintainable Python backend using Django and Django REST Framework.
- Design and consume versioned REST APIs.
- Use MySQL 8.0 and Django ORM for persistent data.
- Build a React frontend that communicates with the backend.
- Demonstrate authentication, authorization, validation, testing, and deployment fundamentals.
- Apply software engineering practices to a realistic e-commerce domain.

## Planned technology stack

| Area | Technology |
|---|---|
| Backend | Python 3.11+, Django 5.2, Django REST Framework |
| Database | MySQL 8.0 (InnoDB, `utf8mb4`) |
| Authentication | Custom Django user model (`email` login) and Simple JWT |
| API documentation | drf-spectacular / OpenAPI 3 |
| Frontend | React, Vite, JavaScript (ES6+), React Router, CSS Modules |
| Testing | Backend: pytest, pytest-django, factory-boy; Frontend: Vitest, React Testing Library |
| Runtime / deployment | Docker, Docker Compose, Gunicorn, WhiteNoise |
| Version control | Git and GitHub (with GitHub Actions CI) |

The frontend manages JavaScript dependencies in `frontend/package.json`. Python dependencies are managed in a single canonical file at the repository root: `requirements.txt`.

## Planned modules

- **Accounts:** registration, login, roles, and permissions.
- **Catalog:** categories, products, SKUs, and product images.
- **Inventory:** stock quantities and stock movement history.
- **Customers:** customer profiles and delivery addresses.
- **Cart:** shopping carts and cart items.
- **Orders:** checkout, order items, order status, and status history.
- **Reports:** basic sales, order, and inventory summaries.

## Repository structure

```text
ecommerce-management-system/
├── backend/
│   ├── config/
│   ├── apps/
│   ├── Dockerfile
│   └── manage.py
├── frontend/
│   ├── src/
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
├── INSTALL.md
├── requirements.txt
└── README.md
```

## Getting started

1. Follow the step-by-step [Installation & Site Settings Guide](INSTALL.md) to clone, configure `.env` / MySQL 8.0, seed demo data, and run both servers.
2. Review [Development Setup](docs/development-setup.md) for daily dev commands.
3. Review [Architecture](docs/architecture.md) and [System Design](docs/system-design.md).
4. Follow the [Project Roadmap](docs/project-roadmap.md) and [API Guidelines](docs/api-guidelines.md).
5. Use the [Testing Strategy](docs/testing-strategy.md) when adding features.

## Documentation

| Document | Purpose |
|---|---|
| [Installation & Settings](INSTALL.md) | Complete clone, `.env`, MySQL, PayPal, and first-run setup guide |
| [Architecture](docs/architecture.md) | Application structure and technology choices |
| [System Design](docs/system-design.md) | Workflows, actors, entities, and system behaviour |
| [Development Setup](docs/development-setup.md) | Local environment and daily workflow |
| [API Guidelines](docs/api-guidelines.md) | REST endpoint and response conventions |
| [Testing Strategy](docs/testing-strategy.md) | What and how to test |
| [Project Roadmap](docs/project-roadmap.md) | Implementation milestones and completion status |
| [Contributing](CONTRIBUTING.md) | Branching, code quality, and contribution workflow |

## Security and data

- Do not commit secrets, `.env` files, access tokens, or real customer data.
- Use environment variables for credentials and environment-specific configuration.
- Never store plain-text passwords or payment-card details.
- Enforce authorization in the backend, not only in the frontend.
- Use synthetic data for development and tests.

See [Architecture](docs/architecture.md) for additional security principles.

## Project status

Core modules (`accounts`, `customers`, `catalog`, `inventory`, `cart`, `orders`, `reports`) and the React frontend are implemented and verified locally against MySQL 8.0. See [Project Roadmap](docs/project-roadmap.md) for milestone tracking.

## License

No license has been selected yet. Add a `LICENSE` file only after choosing a license whose terms you understand and intend to use.
