# Installation & Site Settings Guide

This guide explains how to clone, configure, install, and run the **E-commerce Management System** (`StoreHub`) on a fresh local system using **Python 3.11+**, **Django 5.2**, **MySQL 8.0**, and **React (Vite)**.

---

## 1. Prerequisites

Ensure the following tools are installed on your machine:

- **Git**
- **Python 3.11+** (`python3 --version`)
- **MySQL 8.0+** (`mysql --version`) — or **Docker & Docker Compose**
- **Node.js 18+** (LTS 20+ recommended) and **npm** (`node -v && npm -v`)

---

## 2. Clone the Repository

```bash
git clone <your-repository-url>
cd ecommerce-management-system
```

---

## 3. Configure Site Settings (`.env` & `frontend/.env.local`)

### 3.1 Backend & Site Settings (`.env`)

Copy `.env.example` to `.env` at the repository root:

```bash
cp .env.example .env
```

Review and update the variables in `.env`:

| Variable | Default / Example | Description |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.local` | Settings module (`local`, `test`, or `prod`) |
| `DJANGO_SECRET_KEY` | `replace-with-a-local-development-secret` | Unique random Django secret key |
| `DJANGO_DEBUG` | `True` | Set `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated allowed hostnames |
| `DB_ENGINE` | `django.db.backends.mysql` | Django database backend (`MySQL 8.0`) |
| `DB_NAME` | `ecommerce_db` | Primary MySQL database name |
| `DB_USER` | `ecommerce_user` | MySQL username |
| `DB_PASSWORD` | `replace-with-a-local-password` | MySQL user password |
| `DB_HOST` | `127.0.0.1` | MySQL host (`db` when running inside Docker Compose) |
| `DB_PORT` | `3306` | MySQL TCP port |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins for CORS & `Idempotency-Key` |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Trusted origins for CSRF checks |
| `JWT_REFRESH_COOKIE_SECURE` | `False` | Set `True` on HTTPS deployments |
| `JWT_REFRESH_COOKIE_SAMESITE` | `Lax` | Refresh cookie `SameSite` policy |
| `PAYPAL_MODE` | `sandbox` | PayPal environment: `sandbox` or `live` |
| `PAYPAL_CLIENT_ID` | *(empty)* | PayPal Developer REST app Client ID (optional for COD-only testing) |
| `PAYPAL_CLIENT_SECRET` | *(empty)* | PayPal Developer REST app Secret (keep private, never commit) |
| `PAYPAL_CURRENCY` | `USD` | 3-letter ISO currency code sent to and verified against PayPal captures |
| `PAYPAL_MERCHANT_ID` | *(empty)* | Optional strict PayPal payee merchant ID verified during capture |
| `FRONTEND_BASE_URL` | `http://localhost:5173` | Base frontend URL used for PayPal Standard return/cancel redirects |

> **Production deployments (`config.settings.prod`):** Startup fails fast with `ImproperlyConfigured` if `DJANGO_SECRET_KEY` or `DB_PASSWORD` is missing or left at local development placeholders.

### 3.2 Frontend Settings (`frontend/.env.local`)

Copy `frontend/.env.example` to `frontend/.env.local`:

```bash
cp frontend/.env.example frontend/.env.local
```

Default contents:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

If you run Django on a different port (for example `8001`), update `VITE_API_BASE_URL` and restart the Vite dev server. Always read the API base URL via `import.meta.env.VITE_API_BASE_URL` in services rather than hard-coding URLs inside UI components.

---

## 4. Set Up MySQL 8.0 Database

Make sure your local MySQL 8.0 service is running, then create the application database, user, and test-database privileges (needed by `pytest`):

**Linux (if MySQL is stopped):**
```bash
sudo service mysql start
```

**Create database and user:**
```bash
mysql -u root -p -e "
CREATE DATABASE IF NOT EXISTS ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'ecommerce_user'@'localhost' IDENTIFIED BY 'replace-with-a-local-password';
CREATE USER IF NOT EXISTS 'ecommerce_user'@'127.0.0.1' IDENTIFIED BY 'replace-with-a-local-password';
GRANT ALL PRIVILEGES ON ecommerce_db.* TO 'ecommerce_user'@'localhost';
GRANT ALL PRIVILEGES ON ecommerce_db.* TO 'ecommerce_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON test_ecommerce_db.* TO 'ecommerce_user'@'localhost';
GRANT ALL PRIVILEGES ON test_ecommerce_db.* TO 'ecommerce_user'@'127.0.0.1';
FLUSH PRIVILEGES;
"
```

Make sure the password matches `DB_PASSWORD` in `.env`.

> **Note:** The project uses pure-Python `PyMySQL` + `cryptography` (configured in `backend/config/__init__.py`), so you do **not** need `libmysqlclient-dev` OS headers to install Python dependencies.

---

## 5. Install Backend & Initialize Database

From the repository root (Python dependencies are managed in the single canonical root `requirements.txt` — do not create a second `requirements.txt` inside `backend/`):

```bash
python3 -m venv .venv
source .venv/bin/activate      # On Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Apply Django migrations, seed demo data (59 hierarchical categories, 48 sample products, placeholder images, and demo accounts), or create your own admin superuser:

```bash
python backend/manage.py migrate
python backend/manage.py seed_demo
```

Optional — create an additional superuser manually:

```bash
python backend/manage.py createsuperuser
```

### Seeded Demo Accounts (`seed_demo`)

- **Customer account:** `demo.customer@example.com` / `DemoPassword123!`
- **Store Admin account:** `demo.admin@example.com` / `DemoAdminPassword123!`

---

## 6. Install Frontend Dependencies

From the repository root:

```bash
cd frontend
npm install
cd ..
```

*(If `npm install` hangs on Linux / Node 18 due to IPv6 DNS resolution, run `NODE_OPTIONS=--dns-result-order=ipv4first npm install`.)*

---

## 7. Run the Application Locally

Start the backend and frontend in two separate terminals:

**Terminal 1 — Django Backend (`http://127.0.0.1:8000/`):**
```bash
source .venv/bin/activate
python backend/manage.py runserver 127.0.0.1:8000
```

**Terminal 2 — React Frontend (`http://localhost:5173/`):**
```bash
cd frontend
npm run dev
```

### Key Local URLs

- **Storefront & Admin UI:** `http://localhost:5173/`
- **OpenAPI / Swagger Docs:** `http://127.0.0.1:8000/api/docs/`
- **OpenAPI Schema JSON/YAML:** `http://127.0.0.1:8000/api/schema/`
- **Health Check:** `http://127.0.0.1:8000/api/v1/health/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`

---

## 8. Enabling PayPal Standard & PayPal Express Checkout (Optional)

Cash on Delivery (`COD`) works out of the box with no third-party keys. To enable live or sandbox **PayPal Standard** and **PayPal Express Checkout**:

1. Create an application in the [PayPal Developer Dashboard](https://developer.paypal.com/).
2. Copy your **Client ID** and **Secret** into `.env`:
   ```dotenv
   PAYPAL_MODE=sandbox
   PAYPAL_CLIENT_ID=your-paypal-client-id
   PAYPAL_CLIENT_SECRET=your-paypal-client-secret
   FRONTEND_BASE_URL=http://localhost:5173
   ```
3. Restart the Django server (`manage.py runserver`) so it picks up the updated `.env` values.

---

## 9. Alternative: Docker Compose (MySQL + Backend)

If you prefer running **MySQL only** inside Docker while developing Django locally:

```bash
docker compose up -d db
```

Or run both **MySQL and the Django backend** with Docker:

```bash
cp .env.example .env
# Edit .env (set DB_PASSWORD and DJANGO_SECRET_KEY)
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_demo
```

Then run the React frontend locally via `cd frontend && npm install && npm run dev`.

---

## 10. Verify Installation (Tests & Checks)

**Backend (`backend/`):**
```bash
source .venv/bin/activate
python backend/manage.py check
python backend/manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yaml
cd backend && coverage run -m pytest && coverage report
```

**Frontend (`frontend/`):**
```bash
cd frontend
npm run lint
npm test
npm run build
```

---

## 11. Common Troubleshooting

- **Port `8000` already in use:** Check what is listening (`ss -tlnp | grep 8000`), stop the conflicting process, or run Django on `8001` (`runserver 127.0.0.1:8001`) and update `VITE_API_BASE_URL` in `frontend/.env.local`.
- **MySQL connection refused (`2003`):** Verify MySQL is running (`sudo service mysql status`), `DB_PORT=3306`, and credentials in `.env` match your MySQL user.
- **Test DB permission error in `pytest`:** Ensure `GRANT ALL PRIVILEGES ON test_ecommerce_db.*` was executed for `ecommerce_user`.
- **CORS / PayPal / Checkout `Failed to fetch`:** Confirm `CORS_ALLOWED_ORIGINS` includes the exact browser URL (`http://localhost:5173`) and that the Django backend is running on the same host/port configured in `frontend/.env.local`.
