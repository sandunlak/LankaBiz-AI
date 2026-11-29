# LankaBiz AI — API Design

## 1. API principles

- Browser-to-backend communication uses HTTPS REST with JSON payloads.
- The public API is versioned under `/api/v1` at an API Gateway. The gateway
  routes each business endpoint to its owning FastAPI service; each service
  publishes its own OpenAPI description.
- API schemas are not database models. Validate request DTOs, authorize the
  operation, then call a domain application service.
- PostgreSQL is authoritative. Never expose database credentials or direct
  database access to the browser, ML client, or LLM.
- Interactive writes use a database transaction and an idempotency key where
  retries could create a second transaction.
- Long-running work returns an owner-scoped job/batch reference
  (`202 Accepted`) and is completed by a RabbitMQ worker.
- Error responses are consistent and safe: do not expose SQL, stack traces,
  secrets, or internal infrastructure names.

## 2. Request/response conventions

### Base URL and headers

Production can route the frontend and API under one site, such as
`https://app.example/...` and `https://app.example/api/v1/...`, or use a
separate API subdomain. Prefer a same-origin path at the edge to reduce CORS
surface area; if separate origins are used, allow only the approved frontend
origins.

Authenticated request:

```http
Authorization: Bearer <short-lived OIDC access token>
Content-Type: application/json
X-Request-ID: <optional client correlation id>
Idempotency-Key: <required for retry-sensitive creates>
```

The browser sends its short-lived Cognito access token only to the API
Gateway. The gateway/Authorization Service resolves application permissions
and forwards a separate short-lived RS256-signed permission-context JWT to
each owning service. Services accept only that context, never Cognito tokens
or unsigned identity/role headers. It must include `iss`, service-specific
`aud`, `sub`, `permissions` (a string array), `iat`, and `exp`. Catalog and
Retail Operations use audiences `lankabiz-catalog` and
`lankabiz-retail-operations`, respectively. Each service validates signature,
issuer, audience, required claims and expiry, then checks the exact permission
for the endpoint. Permission contexts may live for no more than five minutes.
The verification public key is mounted as a file; private
signing keys are not stored in these services or the repository.

The gateway validates an incoming request ID or creates one, then forwards
the correlation ID to services and includes it in responses. Services
authorize every operation; do not treat a gateway route or request ID as an
authorization credential.

### JSON and naming

- JSON field names use `snake_case` to match FastAPI/Python conventions.
- IDs exposed in API responses are opaque strings; do not require clients to
  know PostgreSQL sequences or internal joins.
- Dates use ISO `YYYY-MM-DD`; timestamps include an explicit offset when
  they represent an absolute instant. Current sale source time has no
  timezone, so define the shop's local-time policy before treating it as an
  absolute timestamp.
- Money is serialized as decimal strings or exact JSON decimals according to
  the client contract; never use JavaScript binary floating-point arithmetic
  to calculate totals.
- Preserve `null` for unknown data. In particular, the two missing POS days
  must not be presented as zero sales.

### Pagination and filtering

List routes require bounded pagination. Use cursor pagination for transaction
history; a cursor should be opaque and stable, ordered by a unique tuple such
as `(sold_at, sale_id)`. Apply validated filters such as date range, product,
category, and supplier. Set a maximum page size and return
`next_cursor` when more results exist.

### Error shape

Use a Problem Details-style response with a stable application code and
request ID:

```json
{
  "type": "https://api.example/errors/validation",
  "title": "Request validation failed",
  "status": 422,
  "code": "invalid_quantity",
  "detail": "Quantity must be greater than zero.",
  "request_id": "server-generated-correlation-id"
}
```

Use appropriate HTTP statuses: `400` malformed request, `401` missing/invalid
identity, `403` insufficient permission, `404` resource absent,
`409` idempotency/business conflict, `422` valid JSON with invalid business
fields, `429` rate limit, and `5xx` unexpected server failure. Return field
errors as structured details without sensitive internals.

## 3. Implemented product and supplier APIs

The following service endpoints are implemented under `/api/v1`. The edge
gateway/AuthZ service is still external to this repository; it must perform
the Cognito-to-permission-context exchange before these routes can be used
from the browser.

| Method and path | Owner | Required permission | Behavior |
|---|---|---|---|
| `GET /categories` | Catalog | `catalog:read` | List normalized categories |
| `POST /categories` | Catalog | `catalog:manage` | Create category |
| `PATCH /categories/{category_id}` | Catalog | `catalog:manage` | Rename category |
| `GET /products` | Catalog | `catalog:read` | Search by SKU/name; filter category, active state; bounded limit/offset |
| `POST /products` | Catalog | `catalog:manage` | Create product with its initial effective-dated price |
| `GET /products/{product_id}` | Catalog | `catalog:read` | Read product and currently effective price |
| `PATCH /products/{product_id}` | Catalog | `catalog:manage` | Update name/category/unit/reorder level/active state; SKU is immutable |
| `GET /products/{product_id}/prices` | Catalog | `catalog:read` | Read append-only price history |
| `POST /products/{product_id}/prices` | Catalog | `catalog:manage` | Add an effective-dated selling/cost price |
| `GET /suppliers` | Retail Operations | `suppliers:read` | Search code/name; filter active state; bounded limit/offset |
| `POST /suppliers` | Retail Operations | `suppliers:manage` | Create supplier using only supported fields |
| `GET /suppliers/{supplier_id}` | Retail Operations | `suppliers:read` | Read supplier |
| `PATCH /suppliers/{supplier_id}` | Retail Operations | `suppliers:manage` | Update name/lead time/active state; code is immutable |
| `GET /suppliers/{supplier_id}/purchases` | Retail Operations | `purchases:read` | Read received purchase history with stable cursor pagination |
| `GET /suppliers/{supplier_id}/products` | Retail Operations | `purchases:read` | Derive related product SKUs and totals from received purchase lines |

Permission names are deliberately enforced by each service. The Authorization
Service must map owner/manager/cashier/inventory-manager role grants to these
permissions; a role-to-permission matrix is not silently hard-coded in the
Catalog or Retail Operations services. Every create/update and price change
writes an audit row in the same service database transaction.

Supplier/product association is historical only: `/suppliers/{id}/products`
groups `purchase_items` by external `product_sku`. There is no
`product_suppliers` table or preferred-vendor workflow. Purchase history
returns an empty list until an approved receipt/import workflow writes those
rows. The supplied processed datasets were not imported because their source
documentation identifies the names/prices as synthetic and fictional.
The purchase-history endpoint returns a `next_cursor` when another page is
available; the frontend's “Load older purchases” action requests subsequent
pages without offset-based skips when new receipts arrive.

The frontend expects the Gateway's authenticated `GET /api/v1/me` response to
contain `sub`, `display_name`, optional `email`, `roles` (known LankaBiz role
names), and effective `permissions`. That route belongs to the not-yet-built
Authorization Service and is not implemented by either business service.

## 4. Remaining API surface (proposed)

Other routes below remain a contract sketch; exact fields and policies must
be confirmed before implementation.

| Public route | Owner | Intent | Access |
|---|---|---|
| `GET /health/live`, `GET /health/ready` | Each service | Process liveness / dependency readiness | Internal health check |
| `GET /api/v1/me` | Authorization | Current user identity and effective permissions | Authenticated |
| `GET /api/v1/products` | Catalog | Search/filter products and categories | Authenticated; read permission |
| `POST /api/v1/products` | Catalog | Create product | Manager/owner |
| `PATCH /api/v1/products/{product_id}` | Catalog | Update permitted product fields | Manager/owner |
| `GET /api/v1/products/{product_id}/prices` | Catalog | Read price history | Authenticated; read permission |
| `POST /api/v1/products/{product_id}/prices` | Catalog | Add a new effective-dated price | Manager/owner |
| `GET /api/v1/suppliers` | Retail Operations | Search suppliers | Authenticated; read permission |
| `POST /api/v1/sales` | Retail Operations | Post sale header, lines, and stock movements atomically | Cashier/manager |
| `GET /api/v1/sales`, `GET /api/v1/sales/{sale_id}` | Retail Operations | Search/read invoice history | Role-scoped read |
| `POST /api/v1/purchases/receipts` | Retail Operations | Record goods actually received | Inventory staff/manager |
| `GET /api/v1/purchases` | Retail Operations | Search received purchase history | Role-scoped read |
| `GET /api/v1/inventory/stock` | Retail Operations | Read current stock by product | Inventory/read permission |
| `POST /api/v1/inventory/adjustments` | Retail Operations | Record approved stock-count adjustment | Inventory manager/owner |
| `POST /api/v1/returns` | Retail Operations | Record a return/refund and restock decision | Cashier/manager |
| `POST /api/v1/wastage` | Retail Operations | Record wastage | Inventory staff/manager |
| `GET /api/v1/reports/sales`, `GET /api/v1/reports/stock` | Analytics and Import | Read bounded analytical summaries | Role-scoped read |
| `POST /api/v1/forecasting/jobs` | Forecasting | Queue a forecast/batch analysis | Analyst/manager/owner |
| `GET /api/v1/forecasting/jobs/{job_id}` | Forecasting | Read forecast job state/result | Job owner/authorized role |
| `POST /api/v1/assistant/messages` | Assistant | Ask the approved assistant with bounded request context | Authenticated; assistant permission |
| `GET /api/v1/import-batches` | Analytics and Import | Review historical import runs | Owner/admin |
| `GET /api/v1/admin/users/{user_id}/roles`, `PUT /api/v1/admin/users/{user_id}/roles` | Authorization | Review/update application role grants | Owner/admin; audited |

These are public gateway paths; deployment routing maps them to private
service endpoints. Service-to-service calls use authenticated internal
channels and separate service identities, such as workload identity/mTLS or
short-lived service tokens. The gateway validates Cognito identity and
resolves application roles through the Authorization Service, then forwards
a short-lived signed permission context. Each service verifies its audience,
signature, expiry, and required permission. The exact transport mechanism
is a deployment decision. Services must not trust caller identity supplied
only in an unsigned header. Services do not share database tables.
Event-driven updates are asynchronous and can be eventually consistent.

Historical CSV import should initially be a controlled operator workflow, not
a public upload route. If a browser-based import UI is later approved, use a
separate admin permission, private object storage, file-size/type limits,
malware scanning where appropriate, dry-run validation, and an explicit
review/commit step. Never import through checkout or receipt endpoints.

The approved schema models received purchases, not pending purchase orders.
Do not expose an order-placement workflow until the database design is
extended to represent order lifecycle and partial receipts.

The current database design has `import_batches`, but it does not yet define
service-owned outbox/inbox tables, durable forecast results, idempotency-key
storage, or assistant conversation storage. The need for outbox/inbox,
idempotency, durable jobs, and forecast results is approved for the revised
design, but the service-owned schema details still need review. Forecast/job
routes require service-owned durable job state; import status can initially
use `import_batches`. Do not promise durable job status or transcript history
until its storage and retention have been designed. The approved single
database schema must be partitioned and reviewed for service ownership before
implementation; cross-service foreign keys and shared-table reads are not
part of this API design.

## 5. Important write contracts

### Create a sale

Example request (simplified):

```json
{
  "invoice_number": "client-generated-or-server-assigned",
  "items": [
    {
      "product_id": "opaque-product-id",
      "quantity": "1.500",
      "discount_lkr": "0.00"
    }
  ]
}
```

The backend must:

1. Authenticate and authorize the cashier.
2. Retail Operations requests current product/price details from Catalog
   over an authenticated internal API. The client-supplied product or price
   data is never authoritative. Define an explicit approved override policy
   if cashiers may change prices.
3. Validate active products, units, positive quantity, discount policy, and
   the request idempotency key.
4. Recheck available stock under a transaction/locking strategy; Redis is
   not sufficient for this check.
5. Insert the sale, sale items with accepted price snapshots, and
   corresponding negative inventory movements in one Retail Operations
   PostgreSQL transaction.
6. Write the local audit record and an outbox event in that transaction once
   those schema additions are included. Do not imply that a separate broker
   publish is atomic with the database write.
7. Commit once; return the persisted invoice and totals. On retry with the
   same idempotency key, return the original result, not a second sale.

The current schema proposal has a unique invoice number and enforces one
product per invoice line. Service-owned idempotency-key and outbox storage
are approved requirements but must be designed and included before production
checkout. The sale-void/reversal lifecycle remains a separate business and
schema decision.

### Receive a purchase

The receipt endpoint records quantities actually received and purchase costs.
It inserts the purchase header/items and positive stock movements atomically.
It is not a pending-order endpoint. A supplier's invoice number plus supplier
is checked for duplication; retry behavior uses an idempotency key.

### Return and wastage

- A return request carries the product, quantity, refund, reason, original
  invoice reference, and whether it is restocked. Link to a sale item only
  after verification. A positive stock movement is created only for a
  restocked return.
- A wastage request carries product, quantity, reason, and event date/time.
  It creates a negative movement in the same transaction.
- Rejections such as unknown products or invalid amounts return explicit
  errors; do not default invalid/missing quantities to zero.

## 6. Asynchronous API flow

```mermaid
sequenceDiagram
    actor User
    participant UI as React UI
    participant Gateway as API Gateway
    participant Service as Owning FastAPI service
    participant DB as Service PostgreSQL
    participant Publisher as Outbox publisher
    participant MQ as RabbitMQ
    participant Worker as Worker

    User->>UI: Request forecast/import/report
    UI->>Gateway: POST /api/v1/forecasting/jobs
    Gateway->>Service: Route request + trusted identity context
    Service->>Service: Verify identity, authorize, validate
    Service->>DB: Persist job and outbox event in one transaction
    Service-->>UI: 202 Accepted + owner-scoped job_id
    Publisher->>DB: Read committed outbox event
    Publisher->>MQ: Publish versioned message
    MQ->>Worker: Deliver job
    Worker->>Service: Fetch approved data via API / consume events
    Worker->>Worker: Train, forecast, import, or render
    Worker->>DB: Persist outcome/status in owning service
    Worker-->>MQ: Acknowledge after durable success
    UI->>Gateway: GET /api/v1/forecasting/jobs/{job_id}
    Gateway->>Service: Route authorized status request
    Service->>DB: Read owner-scoped status/result metadata
    Service-->>UI: queued/running/succeeded/failed
```

If RabbitMQ delivery is at-least-once, job handlers must be idempotent.
Persisted job state and a broker message are not automatically atomic; each
publishing service needs an approved local outbox and each consumer needs
deduplication/inbox state. `import_batches` stores import outcomes; each
other durable job-status endpoint needs state owned by its service. Do not
persist assistant transcripts unless their access and retention policy is
approved.

## 6. Authentication and authorization

- Use OIDC Authorization Code + PKCE in the browser; AWS Cognito handles
  sign-in and credential lifecycle.
- Send a short-lived access token in `Authorization: Bearer`.
- The gateway validates signature/JWKS, issuer, audience, expiry, and
  required claims, then resolves the Cognito issuer/subject and effective
  roles through the Authorization Service.
- The Authorization Service owns identity mapping, role grants, and
  role-to-permission mapping in its own database. It stores no passwords.
- The gateway forwards a short-lived signed permission context; every
  service validates the trusted caller/service identity and authorizes its
  own operation. Do not rely on unsigned identity headers.
- Replace the existing `app_users.password_hash` proposal with the
  Authorization Service's verified issuer/subject mapping and role grants.
- Apply permissions in backend services, not just by hiding buttons in
  React. Example permissions include `sales:create`,
  `inventory:adjust`, `imports:review`, and `reports:read`.
- Every assistant tool uses the same user identity and permission policy as
  its corresponding API action.
- If an eventual browser session uses cookies instead of bearer tokens,
  implement CSRF defenses, `Secure`, `HttpOnly`, and appropriate `SameSite`
  settings; do not mix the two models without a clear design.

## 7. API security and boundaries

- Browser clients can call only the public HTTPS gateway; service APIs,
  databases, Redis, RabbitMQ, workers, and object storage remain private.
- Strict request schemas and size limits; parameterized SQL; no user input
  concatenated into SQL or model prompts.
- Rate-limit sign-in-adjacent, search, report, forecast, and assistant routes.
- CORS allowlists only approved frontends; CSP and output escaping reduce
  browser injection risk.
- Require idempotency keys for retry-sensitive create operations. They
  supplement, not replace, relational unique constraints.
- Do not expose stack traces, SQL details, access tokens, internal hostnames,
  or LLM provider credentials in errors.
- Admin/import routes require explicit elevated permissions and audit events.
- Role-grant changes are restricted to owner/admin and recorded in the
  Authorization Service's audit history.
- API responses expose only fields required by the user's role and task.

## 8. Beginner-friendly explanation

- An API is a menu of requests the frontend is allowed to make. For example,
  a cashier asks `POST /api/v1/sales` to record a sale.
- The frontend sends a structured request through the gateway to the owning
  service. That service checks the caller and business rules before
  SQLAlchemy writes to its PostgreSQL database.
- A `201 Created` response means a sale was recorded now. A `202 Accepted`
  response means a worker has been asked to do something later, such as
  prepare a forecast.
- An access token is a signed pass showing who signed in. The backend checks
  the pass and the user's permission for each operation.
- An idempotency key is like a receipt number for a request: if the network
  retries the same sale request, the server can return the first result
  instead of selling it twice.
- `null` means “not known.” It must not be displayed as “zero sold” for the
  missing POS days.

The API and architecture direction are approved. Implementation remains
paused pending review of the revised service-owned database design and
remaining policies.
