# Development Setup

This guide describes the local development workflow for the E-commerce Management System. Update this document whenever commands, environment variables, or tooling change.

## Prerequisites

Install the following:

- Python 3.11 or newer
- MySQL 8.0+ (local installation or Docker + Docker Compose)
- Node.js LTS (20+) and npm
- Git

## 1. Clone the repository

```bash
git clone <your-github-repository-url>
cd ecommerce-management-system
```

Replace `<your-github-repository-url>` with the actual repository URL.

## 2. Create a Python virtual environment

From the repository root:

```bash
python3 -m venv .venv
```

Activate it:

**Linux / macOS**
```bash
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

## 3. Install backend dependencies

Python dependencies are managed in the single canonical root manifest (`requirements.txt`):

```bash
pip install -r requirements.txt
```

Do not create a second `requirements.txt` inside `backend/`.

## 4. Configure environment variables

Create a local `.env` file from `.env.example` at the repository root. Never commit `.env`.

Example backend & database variables:

```dotenv
DJANGO_SETTINGS_MODULE=config.settings.local
DJANGO_SECRET_KEY=replace-with-a-local-development-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=ecommerce_db
DB_USER=ecommerce_user
DB_PASSWORD=replace-with-a-local-password
DB_HOST=127.0.0.1
DB_PORT=3306

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Frontend environment variables (`frontend/.env.local`):

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Use securely generated secrets and unique credentials in any shared or deployed environment.

## 5. Create the MySQL database (local or Docker)

Either create a local MySQL 8.0 database and user matching `.env` (using `utf8mb4`), or start MySQL via Docker Compose once `docker-compose.yml` is added:

```sql
CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'ecommerce_user'@'localhost' IDENTIFIED BY 'replace-with-a-local-password';
GRANT ALL PRIVILEGES ON ecommerce_db.* TO 'ecommerce_user'@'localhost';
-- Needed if running Django/pytest test database creation:
GRANT ALL PRIVILEGES ON `test_ecommerce_db`.* TO 'ecommerce_user'@'localhost';
FLUSH PRIVILEGES;
```

Or with Docker Compose:

```bash
docker compose up -d db
```

Never use a production database for local development.

## 6. Run Django migrations and create an admin user

From `backend/`:

```bash
cd backend
python manage.py migrate
python manage.py createsuperuser
# Optional: populate synthetic demo catalog, inventory, and sample accounts
python manage.py seed_demo
```

## 7. Start the backend

From `backend/`:

```bash
python manage.py runserver
```

Default backend URLs:

- API base: `http://127.0.0.1:8000/api/v1/`
- Health check: `http://127.0.0.1:8000/api/v1/health/`
- OpenAPI docs: `http://127.0.0.1:8000/api/docs/`

## 8. Start the frontend

From `frontend/`:

```bash
cd frontend
npm install
npm run dev
```

Vite runs by default at `http://localhost:5173/`. Always read the API base URL from `import.meta.env.VITE_API_BASE_URL` rather than hard-coding URLs in components.

## 9. Run tests

### Backend tests (`backend/`)

```bash
pytest
```

With coverage:

```bash
coverage run -m pytest
coverage report
```

### Frontend tests (`frontend/`)

```bash
npm test
npm run lint
npm run build
```

## Troubleshooting

- **Database connection error:** confirm the MySQL service is running (`sudo systemctl status mysql`), `.env` matches `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` (`3306`), and the user has privileges on `test_ecommerce_db` when running `pytest`.
- **Missing package:** verify `.venv` is active and run `pip install -r requirements.txt`.
- **Migration error:** confirm the app is listed in `INSTALLED_APPS` and inspect `python manage.py makemigrations --check --dry-run`.
- **CORS / refresh cookie error:** ensure `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` match the exact Vite origin (`http://localhost:5173`) and `credentials: "include"` is configured in the frontend client.
- **Port already in use:** stop the existing process or pass an alternate port (`runserver 8001` or `vite --port 5174`).
- **`npm install` hangs on Linux / Node 18:** force IPv4 DNS resolution with `NODE_OPTIONS=--dns-result-order=ipv4first npm install`.
