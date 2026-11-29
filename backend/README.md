# Catalog service foundation

This is the first runnable LankaBiz AI backend service, structured as a
microservice in line with the approved architecture. It currently provides
only health probes and PostgreSQL/Alembic infrastructure; it does not create
catalog tables or implement product business operations.

## Local setup

Use Python 3.12 or 3.13:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Edit `CATALOG_DATABASE_URL` in `.env` for a local PostgreSQL role and
database. The example uses a placeholder password; do not use it as a
production credential. `.env` is ignored by Git.

Run the API from this directory:

```powershell
.\.venv\Scripts\python -m uvicorn services.catalog.app.main:app --reload
```

OpenAPI/Swagger UI is at `http://127.0.0.1:8000/docs`; ReDoc is at
`http://127.0.0.1:8000/redoc`. Liveness is `GET /health/live`.
`GET /health/ready` probes PostgreSQL and returns 503 without leaking
connection details when the dependency is unavailable.

Run tests:

```powershell
.\.venv\Scripts\python -m pytest
```

Inspect migration state without changing the database:

```powershell
.\.venv\Scripts\python -m alembic -c alembic.ini history
```

The Alembic environment targets only Catalog-owned SQLAlchemy metadata.
There are no domain models or migration revisions yet. Do not run
`upgrade` until the service-owned schema has been reviewed and approved.

## Important files

- `services/catalog/app/main.py` creates the FastAPI application.
- `api/routes/health.py` defines service health endpoints.
- `core/config.py` loads `CATALOG_*` variables from `.env`; secret settings
  use `SecretStr`.
- `core/logging.py` configures standard application logging.
- `db/base.py` holds Catalog's declarative SQLAlchemy metadata.
- `db/session.py` creates a lazy PostgreSQL engine with connection
  pre-ping and a short connection timeout.
- `repositories/health.py` contains the read-only database probe.
- `services/health.py` coordinates the readiness check.
- `schemas/health.py` defines validated health response payloads.
- `migrations/env.py` connects Alembic to Catalog-owned metadata.
- `tests/catalog/` tests endpoints and configuration without requiring
  working PostgreSQL credentials.
