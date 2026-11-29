# LankaBiz AI — Development Progress

## Dataset investigation and design

- Documented the processed CSVs, their quality findings, and their limits in
  [`docs/DATASET_OVERVIEW.md`](./docs/DATASET_OVERVIEW.md).
- Designed the PostgreSQL entities and field dictionary in
  [`docs/DATABASE_DESIGN.md`](./docs/DATABASE_DESIGN.md),
  [`docs/ER_DIAGRAM.md`](./docs/ER_DIAGRAM.md), and
  [`docs/DATA_DICTIONARY.md`](./docs/DATA_DICTIONARY.md).
- Documented service ownership, Cognito/AuthZ, and API boundaries in
  [`docs/SYSTEM_ARCHITECTURE.md`](./docs/SYSTEM_ARCHITECTURE.md),
  [`docs/API_DESIGN.md`](./docs/API_DESIGN.md), and
  [`docs/TECHNOLOGY_DECISIONS.md`](./docs/TECHNOLOGY_DECISIONS.md).
- The processed data is explicitly synthetic. It is not evidence about the
  user's shop, and supplier names/prices are fictional. No processed data was
  seeded or imported into the operational services.

## Backend foundation and Product/Supplier APIs

**Status:** Catalog and Retail Operations business APIs implemented; waiting
for review. PostgreSQL execution and external identity/gateway integration
remain deployment prerequisites.

### Implemented

- Retained the Catalog FastAPI foundation and added service-owned Catalog
  models for categories, products, effective-dated prices, and audit records.
- Added Catalog APIs for category create/rename/list and product
  create/update/search/filter/read, active/deactivate, price create, and
  price history.
- Product SKU is immutable through the API. Product prices are numeric,
  effective-dated rows and are never overwritten.
- Added a separate Retail Operations FastAPI application with its own
  settings, SQLAlchemy metadata, database session, health endpoints, and
  Alembic history.
- Added supplier create/update/search/read and derived supplier purchase
  history/product SKUs. The purchase-line SKU is an external text reference,
  not a Catalog database foreign key.
- Supplier purchase history uses stable cursor pagination, with a frontend
  action to load older pages.
- No preferred-supplier association or supplier contact fields were added:
  the design supports purchase history only and the source files do not
  provide verified contact details.
- Both services write actor, action, entity, before/after values and optional
  request ID to a service-local audit table in the same transaction as each
  write.
- Added shared fail-closed RS256 permission-context validation. Routes check
  `catalog:read`, `catalog:manage`, `suppliers:read`,
  `suppliers:manage`, or `purchases:read`; services reject missing/invalid
  tokens and insufficient permissions. Contexts are limited to five minutes,
  and resource IDs are serialized as strings at the API boundary.
- Added separate initial Alembic migrations for Catalog and Retail
  Operations. They deliberately omit cross-service import-batch foreign keys
  until the Analytics/Import Service owns that contract.
- Backend tests use SQLite and generated test-only keys. PostgreSQL
  credentials were not supplied; no database was created and neither
  migration was applied.

### External integration limits

- The React client now supports Cognito Authorization Code + PKCE, with the
  access token held in memory. Configure the Cognito hosted-UI authority and
  public SPA client ID using `frontend/.env`.
- The Authorization Service, API Gateway, Cognito user pool, and
  `GET /api/v1/me` are not provisioned/implemented in this repository. The
  frontend expects `/me` to return the authenticated subject, display name,
  roles, and effective permissions. The gateway must exchange the Cognito
  access token for the RS256 service-audience permission context; services
  do not accept Cognito tokens directly.
- The service APIs return 503 for valid-looking requests if permission
  verification configuration is missing, by design. The web app cannot
  complete sign-in or live browser API calls until the external components
  and deployment environment are configured.
- The Retail Operations purchase-history tables start empty. The Analytics
  import/receipt workflow is not part of this task. Synthetic purchase data
  was deliberately not inserted into a real operational database.
- Product reorder levels are stored/editable, but the owner confirmation
  described in the approved design is still needed before automated
  inventory actions rely on those thresholds.

## Frontend foundation and Product/Supplier screens

**Status:** Product, Category, and Supplier screens are implemented and
tested; remaining workspaces remain previews.

### Implemented

- Added product search, category assignment/management, selling/cost price
  entry and history, reorder-level editing, and activation/deactivation.
- Added supplier creation/update/search, active-state management, received
  purchase history, and product SKUs derived from recorded purchases.
- Added server-permission-gated write actions, responsive tables, accessible
  form labels, validation feedback, loading/error/empty states, and a typed
  API integration layer.
- Replaced the prototype email/password form with Cognito PKCE redirect
  sign-in; no password is collected or persisted by this application.
- Kept a separate, read-only preview mode with no live business actions.

## Validation

- Backend: `python -m pytest` — all 20 tests pass.
- Catalog and Retail Operations Alembic `upgrade head --sql` — both initial
  PostgreSQL migration scripts render offline; no database was contacted.
- Frontend: `npm test`, `npm run build`, and `npm run lint` pass.
- SQLite API tests cover signed-token validation, permissions, create/update,
  search/filters, duplicate conflicts, price history, supplier history,
  derived SKU relations, and audit-backed business writes.
- Real PostgreSQL migrations, Cognito hosted UI, `/me`, gateway permission
  exchange, and production role-to-permission assignments remain unverified.

See [`backend/README.md`](./backend/README.md) and
[`frontend/README.md`](./frontend/README.md) for setup and operating notes.
