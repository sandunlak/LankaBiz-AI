# LankaBiz AI — Technical System Architecture

## 1. Purpose and baseline

This document describes a proposed technical architecture for the approved
single-shop retail scope. It is a design document only; it does not create
application code, infrastructure, a database, or migrations.

The database design is the source of truth for entities and persistence. The
data-cleaning and source reports identify the current files as synthetic
demonstration data, not records from a real shop. In particular, historical
imports must preserve unknown sales as unknown, avoid creating a second stock
deduction, and make data-quality failures visible.

## 2. Chosen architecture: a small microservice system

You selected microservices as the project direction. This revises the initial
modular-monolith recommendation. The choice is treated as an explicit project
or learning requirement, not as something justified by the current one-shop
data volume. It brings extra network, deployment, observability, and data
consistency work.

Keep the number of services deliberately small. In particular, keep sales,
purchase receipts, returns, wastage, and inventory movements in one **Retail
Operations Service** so each stock-changing operation remains atomic in one
local PostgreSQL transaction. Split only bounded responsibilities whose
ownership is clear:

1. **Catalog Service** — categories, products, and effective-dated prices.
2. **Retail Operations Service** — suppliers, sales/lines, received
   purchases/lines, returns, wastage, inventory movements, and daily stock.
3. **Analytics and Import Service** — controlled imports, import batches,
   calendar and reporting read models.
4. **Forecasting Service** — model training, evaluation, and inference.
5. **Assistant Service** — LangGraph coordination and approved business
   tools; no direct database access.
6. **Authorization Service** — maps verified Cognito identities to
   application roles and permissions; it owns role grants, not passwords.

AWS Cognito is the selected managed OIDC identity provider; it handles
authentication, not application role storage. A dedicated Authorization
Service owns role grants and permission mappings. Each service owns its data
and exposes APIs/events instead of allowing other services to query its
tables.

### Service-context diagram

```mermaid
flowchart LR
    Person[Shop user] -->|HTTPS| Web[React + TypeScript SPA]
    Web -->|OIDC PKCE| IdP[Managed identity provider]
    Web -->|REST/JSON + access token| Edge[API Gateway / WAF]

    Edge --> Catalog[Catalog Service]
    Edge --> Ops[Retail Operations Service]
    Edge --> Analytics[Analytics and Import Service]
    Edge --> Forecast[Forecasting Service]
    Edge --> Assistant[Assistant Service]
    Edge --> AuthZ[Authorization Service]

    Catalog --> CatalogDB[(Catalog PostgreSQL)]
    Ops --> OpsDB[(Operations PostgreSQL)]
    Analytics --> AnalyticsDB[(Analytics PostgreSQL)]
    Forecast --> ForecastDB[(Forecast/job metadata store)]
    AuthZ --> AuthZDB[(Authorization PostgreSQL)]
    Edge -.->|resolve effective permissions| AuthZ
    AuthZ -.->|short-lived signed permission context| Edge

    Ops -->|same-service SQL transaction| OpsDB
    Ops -.->|validated product/price API| Catalog
    Catalog -->|outbox events| MQ[(RabbitMQ)]
    Ops -->|outbox events| MQ
    Analytics -->|import/job messages| MQ
    MQ --> Analytics
    MQ --> Forecast
    MQ --> Assistant

    Catalog <-->|isolated cache namespace| Redis[(Private Redis)]
    Ops <-->|isolated cache namespace| Redis
    Analytics <-->|isolated cache namespace| Redis

    Forecast -->|model artifacts| Objects[(Private object storage)]
    Assistant -->|approved tools call service APIs| Ops
    Assistant -->|approved tools call service APIs| Analytics
    Assistant -->|approved tools call service APIs| Forecast
    Assistant -.->|only after data-policy approval| LLM[External LLM provider]

    CICD[GitHub Actions] --> Registry[Container registry]
    Registry --> Catalog
    Registry --> Ops
    Registry --> Analytics
    Registry --> Forecast
    Registry --> Assistant
    Registry --> AuthZ
```

RabbitMQ messages are asynchronous and at-least-once; they do not replace
local database transactions. A service writes an outbox event in its own
transaction and a publisher forwards it to RabbitMQ. Consumers use
idempotency/inbox records. The current approved schema has neither outbox nor
inbox tables. Include them in the revised service-owned database design
before relying on reliable cross-service event delivery.

### Deployment view

```mermaid
flowchart TB
    Browser[User browser] --> CDN[Static frontend CDN]
    CDN --> Assets[Private-origin static asset storage]
    Browser --> Edge[HTTPS API Gateway / WAF]
    Identity[OIDC provider] --> Browser

    Edge --> K8s[AWS EKS]
    subgraph Services[Private service network]
        K8s --> Cat[Catalog API + worker]
        K8s --> Retail[Retail Operations API]
        K8s --> Ingest[Analytics / Import API + worker]
        K8s --> ML[Forecast API + worker]
        K8s --> AI[Assistant API]
        K8s --> Auth[Authorization API]
    end

    Cat --> CatDB[(Catalog PostgreSQL)]
    Retail --> RetailDB[(Operations PostgreSQL)]
    Ingest --> IngestDB[(Analytics PostgreSQL)]
    ML --> MLDB[(Forecast metadata PostgreSQL)]
    Auth --> AuthDB[(Authorization PostgreSQL)]
    Services --> Broker[(Private RabbitMQ)]
    Services --> Cache[(Private Redis)]
    ML --> ModelStore[(Encrypted model/artifact storage)]

    CI[GitHub Actions with AWS OIDC] --> ECR[Container registry]
    ECR --> K8s
```

AWS service names are candidates, not provisioned resources. EKS is the
selected container platform; it still needs budget, operational ownership,
and cluster-security planning. ECS/Fargate remains a lower-operations
alternative but is not the selected direction. See
[`TECHNOLOGY_DECISIONS.md`](./TECHNOLOGY_DECISIONS.md).

## 3. Frontend architecture

- **React + TypeScript + Vite + Tailwind CSS** build a browser-based single
  page application. Vite produces static assets; the browser never connects
  directly to PostgreSQL, Redis, RabbitMQ, or model storage.
- Organize UI code by business feature (`catalog`, `sales`, `inventory`,
  `purchases`, `returns`, `reports`, `forecasting`, `assistant`) with shared
  app shell, navigation, design tokens, and API client.
- Treat the UI as an interaction layer, not a security or business-rule
  boundary. The backend rechecks permissions, quantities, prices, and stock
  for every request.
- Use typed request/response definitions derived from the owning service's
  OpenAPI document where practical. Show clear loading, empty, validation,
  and permission-error states.
- Keep access tokens out of persistent browser storage such as `localStorage`.
  Use the identity provider's Authorization Code flow with PKCE and a
  short-lived access token held in memory.
- Restrict the production browser origin and API origin to HTTPS. Configure
  development CORS only for the explicit local Vite origin.

## 4. Backend services and data ownership

Each service has its own FastAPI application boundary, SQLAlchemy models and
repositories, Alembic migration history, deployment, credentials, and
PostgreSQL database/schema. A shared PostgreSQL cluster may host separate
databases initially, but service credentials must not read or write another
service's tables. Only the owning service changes its data.

### Product/Supplier implementation partition

The implemented module follows that ownership boundary: Catalog owns
categories, products, prices, and a local audit log. Retail Operations owns
suppliers, received-purchase headers/lines, and a separate local audit log.
Purchase lines refer to Catalog products by external SKU text only; there is
no cross-service database foreign key. Supplier/product history is derived
from received purchase lines; no preferred-supplier association is stored.
Import-batch/source-row references are deferred until the Analytics and
Import Service owns and exposes that contract.

Each FastAPI service validates a short-lived RS256 permission-context JWT
provided by the API Gateway. Its issuer, audience, public-key file, and exact
required permission are configured per service. The browser uses Cognito
Authorization Code + PKCE, keeps its access token in memory, and sends it to
the gateway; services do not accept that Cognito token directly. The
Authorization Service and gateway exchange are not implemented here, so
production sign-in requires those infrastructure components and a `/me`
response containing the current user roles and effective permissions.

| Service | Owns and writes | Reads/communicates through |
|---|---|---|
| Catalog | `categories`, `products`, `product_prices` | Public/gateway API and versioned product/price events |
| Retail Operations | `suppliers`, `sales`, `sale_items`, `purchases`, `purchase_items`, `returns`, `wastage`, `inventory_movements`, `daily_stock`, local audit | Catalog's internal product/price API; publishes committed operations events |
| Analytics and Import | `business_calendar`, `daily_product_sales`, `import_batches`, analytical projections, local audit | Consumes versioned events; invokes owning service import APIs for operational history |
| Forecasting | Forecast run/model metadata, local audit; artifacts in private object storage | Approved Analytics API/read model or curated events; publishes forecast status/results |
| Assistant | No durable conversation data initially; local security/audit metadata as required | Calls allow-listed service APIs with caller identity; external LLM receives minimized context |
| Authorization | Identity-to-application-user mapping, role grants, role-to-permission mapping, local audit | Validates Cognito subject mapping; serves permission-resolution API to the gateway |

The Authorization Service does not store passwords; Cognito owns credentials.
It maps the verified OIDC issuer/subject to application roles. Each other
service records the trusted external subject in its local audit context.
Central audit search can consume copies of service audit/outbox events, but
the owning service retains its authoritative local audit record.

Suggested repository/deployment organization (not files to create yet):

```text
frontend/                         # React SPA
services/
  catalog/                        # FastAPI + SQLAlchemy + Alembic
  retail_operations/              # FastAPI + SQLAlchemy + Alembic
  analytics_import/               # FastAPI + workers + own migrations
  forecasting/                    # FastAPI + ML workers + own migrations
  assistant/                      # FastAPI + LangGraph tools
  authorization/                  # FastAPI + role grants + own migrations
shared-contracts/                 # Versioned API/event schemas only; no shared ORM
platform/                         # Docker, local Compose, deployment configuration
```

Avoid a shared ORM package that lets services bypass ownership boundaries.
Share only stable wire contracts, generated clients, and small non-domain
utilities. The approved single-database design must be partitioned and
re-reviewed for this topology before implementation.

## 5. Runtime communication and transaction rules

1. The browser signs in with Cognito using OIDC Authorization Code + PKCE and
   sends a short-lived bearer token to the API Gateway. The gateway verifies
   the token and resolves current application permissions through the
   Authorization Service.
2. The gateway forwards a short-lived, signed permission context with the
   authenticated request. Each service validates its audience, signature,
   expiry, caller identity, and required permission; it also authenticates
   service-to-service calls. Services must not trust arbitrary caller
   identity headers.
3. Retail Operations asks Catalog for a current product/price quote, then
   writes the sale, lines, and inventory movements in its own PostgreSQL
   transaction. It snapshots the accepted product/price values. If Catalog
   cannot provide a valid quote, checkout fails closed unless a separately
   approved fallback policy exists.
4. Retail Operations inserts an outbox event in the same local transaction.
   A publisher sends it to RabbitMQ; Analytics and other consumers update
   their own data asynchronously.
5. An async request is routed to its owning service. That service records
   durable job state in its own store, publishes/consumes work, and returns
   the service-scoped job ID. A generic cross-service job API needs an
   aggregator or a separate job registry.
6. Redis may accelerate repeat reads/rate limits. A cache miss, stale cache,
   or Redis outage must not change inventory correctness.

Each service uses its own SQLAlchemy session and Alembic migration history.
There is no distributed database transaction. A workflow spanning services
uses an API call plus a saga/compensation policy, or an asynchronous event
with explicit eventual consistency. Keep checkout, purchase receipt, return
restocking, wastage, and their stock movements inside Retail Operations to
avoid a distributed transaction for those critical facts.

The approved database design is a single relational model with cross-table
foreign keys. Before implementation, partition its tables by service, replace
cross-service foreign keys with stable external IDs and API/event
validation, and approve an outbox/inbox and idempotency strategy. A shared
PostgreSQL cluster may be used for cost control, but each service must have a
separate database/schema and restricted credentials.

## 6. Redis and RabbitMQ

### Redis — fast, disposable data

Good initial uses, with isolated namespaces/credentials per service:

- Short-TTL cache for product/category lookup and expensive read-only
  dashboard aggregates.
- Distributed API rate-limit counters and short-lived job progress hints.
- Optional short-lived request coordination where losing the key is safe.

Rules:

- PostgreSQL remains the source of truth. Cache invalidation/expiry must
  prevent stale prices or stock from authorizing a sale.
- Do not use Redis as the only inventory ledger, audit store, or durable job
  queue. Do not use a cache value to approve stock availability.
- Avoid caching user secrets, access tokens, or unnecessary sensitive data.
  Keep Redis private, authenticated, encrypted in transit, and access-limited.

### RabbitMQ — durable work delivery

Use RabbitMQ as a versioned inter-service event bus and for tasks that can
take longer than an interactive request: historical imports, model training,
bulk forecasts, large report exports, and notification delivery. Example
events include `catalog.product-price.changed`,
`retail.sale.posted`, `retail.purchase-received`,
`retail.inventory-changed`, and `forecast.completed`. Messages should contain
event IDs, schema version, correlation ID, aggregate ID, and minimal
metadata—not a full database dump or secrets.

Use durable queues/messages, acknowledgements after successful processing,
bounded retries with backoff, dead-letter queues, correlation IDs, schema
compatibility rules, transactional outboxes, and idempotent consumers with
inbox/deduplication records. A message may be delivered more than once;
consumers must tolerate retries. RabbitMQ is not the final record that work
succeeded: persist job/batch outcome in the owning service's database.

## 7. Background processing

Keep interactive, correctness-critical operations synchronous in one
Retail Operations database transaction: sale posting, receipt posting,
return recording, wastage recording, and stock adjustment. Cross-service
projection updates are asynchronous and may lag.

Use workers for:

- Import file parsing, validation, reconciliation, and batch result creation.
- Model training, evaluation, and bulk product/date forecasts.
- Large CSV/PDF report generation.
- Notifications such as low-stock warnings after committed inventory changes.
- AI workflows that need multiple slow tool/model calls or external delivery.

Return `202 Accepted` and a durable service-scoped job/batch reference for
asynchronous API requests. Provide status through the owning service; do not
make a client wait on a long forecast or import request.

## 8. ML and AI integration

### Forecasting service

- The Forecasting Service is independently deployable per the chosen
  microservice direction. Its FastAPI API handles lightweight inference;
  RabbitMQ workers handle training and bulk product/date forecasts.
- Obtain features through the Analytics API or curated versioned events from
  `daily_product_sales`, `daily_stock`, `business_calendar`, and
  `product_prices`. Do not query another service's database directly.
- Do not treat unknown daily sales as zero. Follow the cleaning report's
  cautions about stockouts and missing POS days.
- Use scikit-learn for preprocessing, validation, and model pipelines;
  evaluate XGBoost as a candidate model rather than assuming it is superior.
- Store versioned model artifacts/manifests in private encrypted object
  storage. A manifest identifies code/feature version, training window,
  evaluation results, and artifact checksum. Synthetic-data accuracy is not
  evidence of real-shop forecasting accuracy.
- Forecast run/job/result tables belong to the Forecasting Service and are
  not present in the approved shared schema. Design and approve them as part
  of the service database split before exposing durable forecast history.

### AI assistant and LangGraph

- LangGraph coordinates assistant steps in the Assistant Service. External
  LLM use is deferred. If a provider is later selected, approve data
  residency, retention, privacy, cost, and redaction rules before sending it
  business context.
- The approved schema has no conversation/transcript tables. Begin
  with request-scoped LangGraph state and bounded recent-message context from
  the client unless durable conversational memory is explicitly approved;
  define retention, deletion, and access controls before persisting prompts
  or responses.
- Expose a strict allow-list of typed tools that call service APIs: for
  example, search Catalog, read Retail Operations stock, summarize
  authorized Analytics, or request a Forecasting job.
- The assistant has no direct database credentials, SQL console, shell,
  arbitrary HTTP, or unrestricted CRUD access. It cannot grant permissions
  or broaden its own tool list.
- Keep read-only tools as the default. Any future write tool (such as drafting
  a reorder or recording an adjustment) must validate permissions and input
  in the normal backend service and require a human confirmation before
  committing.
- Treat model output and tool arguments as untrusted input. Validate with
  typed schemas, authorize every tool call, rate-limit usage, audit actions,
  and avoid sending credentials, secrets, or unnecessary personal data to
  the model provider.
- Return the source/period behind factual answers where possible; distinguish
  a model forecast from a recorded business fact.

## 9. Authentication, authorization, and security boundaries

Use AWS Cognito for managed OpenID Connect with Authorization Code + PKCE.
The Authorization Service owns application role grants and role-to-permission
mapping in its own database. The gateway resolves effective permissions and
issues a short-lived signed permission context; each service validates it
and performs its own permission check. Define token lifetime and revocation
behavior before production. Frontend visibility is never authorization.

Proposed least-privilege roles to confirm with the business:

| Role | Example permissions |
|---|---|
| Owner/admin | Manage users/configuration, review audit/imports, all shop functions |
| Manager | Catalog/pricing, purchasing, returns, reports, stock adjustments |
| Cashier | Create/read permitted sales and record returns under policy |
| Inventory staff | Receive purchases, count/adjust stock, record wastage |
| Analyst | Read approved reports/forecasts; no transaction writes |

The API Gateway validates Cognito tokens and resolves permissions through
Authorization. Each microservice verifies the signed identity/permission
context and authorizes its operation. Implement permission checks at every
service boundary and each assistant tool.

**Database-design follow-up:** the approved `app_users` proposal includes a
`password_hash`. Remove it when revising the schema for Cognito and instead
store the verified issuer/subject mapping and role grants in the
Authorization Service database. Do not implement a second password store or
copy role tables into the business services.

Security boundaries:

- **Browser:** untrusted device/runtime. Enforce HTTPS, CSP, output escaping,
  dependency hygiene, and no embedded secrets.
- **Edge/API/Authorization:** WAF/TLS termination, request-size and rate
  limits, strict CORS, Cognito token validation, permission resolution,
  signed short-lived context, routing, and correlation IDs. The gateway is
  not the only authorization boundary.
- **Service/database:** each service revalidates the trusted caller/service
  identity, validates its contract, authorizes the operation, and uses
  parameterized SQL through SQLAlchemy. Give each service a least-privilege
  database credential; no public database access or cross-service table
  access.
- **Worker/broker/cache:** private network, separate credentials and
  permissions, validated versioned messages, no public broker/Redis
  endpoints.
- **ML/LLM boundary:** no direct database access from a model; only reviewed
  feature/data adapters and approved tools; minimize and redact external
  context.
- **Build/deploy:** GitHub Actions uses short-lived AWS OIDC credentials,
  protected environments, reviewed changes, scanned immutable images, and
  no long-lived cloud keys in repository secrets.

Encrypt traffic in transit and storage at rest, rotate secrets, separate
development/test/production data, and keep audit records protected from
application-user modification. No customer data is present in the current
synthetic dataset; do not infer that production will have no personal data.

## 10. Observability and delivery

- Structured application logs include request/correlation ID, user ID where
  permitted, module, outcome, and duration; never log passwords, tokens, or
  full sensitive payloads.
- Monitor per-service API latency/errors, each database's saturation,
  RabbitMQ queue depth/dead letters, worker retries, Redis health, import
  rejection counts, and model version/forecast failures.
- Use health/readiness endpoints, correlation IDs, centralized AWS
  logs/metrics, and OpenTelemetry distributed traces from the first
  multi-service deployment.
- GitHub Actions should run frontend/backend tests, static checks, dependency
  and container scans, then build and publish immutable images. Deploy with
  environment approval. Run each service's Alembic migrations as a
  controlled, service-scoped deployment step—not automatically from every
  replica at startup.
- Keep each service's migrations backward-compatible across rolling
  deployments. Coordinate event/API compatibility, not a single global
  migration that assumes all services deploy together.

## 11. Operating and evolving the microservice system

You selected independently deployable services at the outset. Keep this
decomposition small and resist splitting every table/domain into a service.
Retail Operations intentionally groups sales, purchasing, returns, wastage,
and inventory to preserve local transaction integrity.

The next safe evolution is not “more services”; it is proving service
ownership, event contracts, automated deployment, observability, and recovery.
Only split Retail Operations later if a measurable team/scaling/isolation
need outweighs the cost of sagas and eventual consistency. Do not let services
share-write another service's database.

## 12. Beginner-friendly explanation

- Think of the React app as the shop counter screen, the API Gateway as the
  reception desk, each FastAPI service as a specialist department, and each
  service's PostgreSQL database as that department's official record book.
- A **microservice** is a separately deployed application that owns its data
  and talks to other services over APIs/events. This gives independent
  deployment but adds network failures and makes cross-service transactions
  harder.
- Sales and inventory are deliberately one service here, so one sale and its
  stock movement can still commit together. Separate services do not share
  one giant transaction.
- Redis is a **scratchpad** for fast, replaceable answers. If it is emptied,
  the official stock count still comes from PostgreSQL.
- RabbitMQ is a **work inbox**. A long report or model training job can wait
  there while the cashier continues serving customers.
- A worker is a background process that takes one inbox task, does the work,
  and records success or failure.
- A machine-learning model estimates future demand from history; it does not
  turn an estimate into a sale or stock movement.
- The AI assistant is like a supervised helper with a short approved menu of
  actions. It asks backend services for permitted facts; it is not allowed to
  query the database freely or change stock on its own.

## 13. Knowledge check

1. Why does the microservice design keep sales and inventory movements inside
   Retail Operations instead of making them separate services?
2. What is the difference between Redis, RabbitMQ, and a service's PostgreSQL
   database in this design?
3. If an AI assistant suggests an inventory adjustment, what must happen
   before stock is changed?

## 14. Decisions still requiring confirmation

- Confirm whether Catalog lookups at checkout may fail closed when Catalog
  is unavailable.
- Cognito OIDC, a dedicated Authorization Service/database for role grants,
  and EKS hosting are selected. Confirm the role/permission matrix and
  operational ownership of the EKS cluster.
- Which notifications, exports, and forecast jobs are required in the first
  release?
- Which LLM provider, if any, is approved, and what business data may it
  receive?
- What are the required uptime, recovery-time, recovery-point, and audit
  retention targets?
- Draft and review the service-owned database split, Authorization schema,
  OIDC identity mapping, and detailed per-service outbox/inbox/idempotency,
  durable-job, and forecast-result schemas before implementation. The need
  for these persistence additions is approved; their detailed schema is not.
  Assistant conversation history remains unapproved and disabled.

The architecture direction and current technology defaults are approved.
Implementation remains paused until the service-owned database design and
remaining operational/business policies are reviewed.
