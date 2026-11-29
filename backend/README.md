# LankaBiz AI backend

The backend now contains two independently configured FastAPI services:

- **Catalog** owns categories, products, effective-dated prices, and its
  service-local audit log.
- **Retail Operations** owns suppliers, received-purchase history, and its
  separate audit log.

Each service has its own SQLAlchemy metadata, database URL and Alembic
migration history. Retail Operations stores a purchase-line product SKU as an
external string; it does not connect to Catalog's database. The product and
supplier initial migrations exist but have **not** been applied to a database.

## Local setup

Use Python 3.12 or 3.13:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Set separate `CATALOG_DATABASE_URL` and `RETAIL_OPS_DATABASE_URL` values in
`.env`. The examples contain placeholder passwords only. Keep real
credentials and the permission-context private signing key out of source
control. Mount the corresponding RSA public verification key file and
configure each service's `*_PERMISSION_CONTEXT_ISSUER`,
`*_PERMISSION_CONTEXT_AUDIENCE`, and
`*_PERMISSION_CONTEXT_PUBLIC_KEY_PATH`.

Run Catalog from `backend/`:

```powershell
.\.venv\Scripts\python -m uvicorn services.catalog.app.main:app --reload --port 8000
```

Run Retail Operations in another terminal:

```powershell
.\.venv\Scripts\python -m uvicorn services.retail_operations.app.main:app --reload --port 8001
```

Both services publish Swagger UI at `/docs`, OpenAPI at `/openapi.json`, and
`/health/live` plus `/health/ready`. Readiness requires the service's own
PostgreSQL database.

## Authentication contract

The browser authenticates through Cognito and sends its short-lived access
token to the API Gateway. The gateway/Authorization Service must exchange
that token for a short-lived RS256-signed permission context before routing
to either business service. The signed context has issuer, service audience,
subject, permission array, issued-at and expiry claims, and a lifetime of no
more than five minutes. The services fail closed: business endpoints return
401 for a missing/invalid context, 403 for an absent permission, and 503 if
verification configuration is missing.

Expected permissions are `catalog:read`, `catalog:manage`,
`suppliers:read`, `suppliers:manage`, and `purchases:read`. The Authorization
Service's role-to-permission mapping and the gateway are not implemented in
this repository. Do not send Cognito tokens directly to the service routes.

## Migrations

Review the environment and target database before running these commands;
they apply schema changes:

```powershell
.\.venv\Scripts\python -m alembic -c alembic.ini upgrade head
.\.venv\Scripts\python -m alembic -c alembic_retail_operations.ini upgrade head
```

To render SQL without connecting or changing a database:

```powershell
.\.venv\Scripts\python -m alembic -c alembic.ini upgrade head --sql
.\.venv\Scripts\python -m alembic -c alembic_retail_operations.ini upgrade head --sql
```

The service-owned migrations intentionally omit import-batch references.
Those belong to the future Analytics and Import Service. They do not seed
product, supplier or purchase rows.

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

API tests use isolated in-memory SQLite databases and generated test-only
RS256 keys, so they do not require live database credentials. They exercise
permission checks, validation, duplicate handling, audit writes, product
price history, supplier updates, and purchase-derived product history.
PostgreSQL connectivity and applying migrations to PostgreSQL remain
unverified until database credentials are deliberately configured.

## Important files

- `services/catalog/app/main.py` and
  `services/retail_operations/app/main.py` create the service applications.
- `app/api/routes/` defines health, Catalog, and supplier endpoints.
- `app/services/` applies write behavior and commits audit records in the
  same transaction.
- `app/repositories/` contains service-local persistence queries.
- `app/models/` defines separate SQLAlchemy metadata; do not share ORM models
  across services.
- `shared/permission_context.py` verifies signed permission-context JWTs and
  checks per-route permission names.
- `services/*/migrations/versions/` contains the separate initial revisions.
- `tests/` covers both services without connecting to PostgreSQL.

See [`../docs/API_DESIGN.md`](../docs/API_DESIGN.md) and
[`../docs/DATABASE_DESIGN.md`](../docs/DATABASE_DESIGN.md) for the API
contract and service-owned schema notes.
