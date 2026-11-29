# LankaBiz AI — Technology Decisions

## Decision status

These are architecture recommendations based on the stated technology
preferences and approved single-shop scope. No packages, services, cloud
resources, or migrations have been created.

## Decision summary

| Area | Recommendation | Why | Revisit when |
|---|---|---|---|
| Application shape | Small microservice system, as selected | Explicit project direction; keep stock-changing operations together in Retail Operations for local transaction integrity | Revisit service boundaries if operating complexity exceeds the value of independent ownership/deployment |
| Service data | One database/schema per service, isolated credentials and migrations | Clear ownership; prevents cross-service table coupling | Revisit physical database hosting for cost, while preserving logical isolation |
| API edge | API Gateway routes public versioned REST endpoints to owning FastAPI services | One public entry point and private service networking | Revisit gateway features/placement as traffic and operational needs become clear |
| Frontend | React + TypeScript + Vite + Tailwind CSS | Matches preference; static SPA and typed UI | SSR/SEO or a public content site becomes a major need |
| API | Python + FastAPI, REST/JSON, OpenAPI | Matches preference; typed request validation and docs | External client, protocol, or latency requirements change |
| Persistence | PostgreSQL + SQLAlchemy + Alembic | Relational constraints suit invoices, line items, stock movements, and audit | A demonstrated workload requires specialized storage |
| Background work | RabbitMQ + workers owned/deployed with the service that owns each job | Durable retries and independent worker scaling without sharing business tables | Revisit queue topology and worker scaling as measured |
| Cache | Redis for disposable cache/rate limits | Reduces repeat-read load without weakening database truth | Metrics show a useful cache target or distributed rate limiting need |
| ML | Python, scikit-learn pipelines; XGBoost evaluated as a candidate | Supports reproducible features/evaluation; no assumption XGBoost is best | Evaluation on permission-based real-shop data supports another approach |
| AI assistant | LangGraph orchestrator with backend-owned tools | Enables controlled multi-step flows while preserving permission checks | A simple function-call flow is sufficient or provider capabilities change |
| Identity and authorization | AWS Cognito OIDC + dedicated Authorization Service/database for application roles | Cognito handles credentials; one service owns role grants and maps them to signed permission context | Revisit only if the business requires a different identity or authorization model |
| Containers | Docker images | Reproducible app/worker builds and portability | Not generally revisited |
| Local development | Docker Compose | Low-friction gateway, services, workers, PostgreSQL, Redis, and RabbitMQ environment | Team workflow dictates another local environment |
| First AWS hosting | AWS EKS (selected) | Matches the chosen Kubernetes direction and can host independently deployed services | Revisit only if operational cost/ownership makes ECS/Fargate preferable |
| Kubernetes | EKS selected; managed stateful services preferred | Kubernetes hosts the service workloads; PostgreSQL, Redis, and RabbitMQ should remain managed where practical | Confirm cluster operations, security, budget, and recovery procedures |
| CI/CD | GitHub Actions with AWS OIDC and protected deployment environments | Matches preference while avoiding long-lived cloud keys | Enterprise controls require a different runner/deployment platform |
| Observability | Structured logs, metrics, correlation IDs, and distributed tracing from first deployment | Cross-service request and event diagnosis is essential in a microservice system | Revisit tooling as SLOs and telemetry volume become known |

## Key decisions and trade-offs

### 1. Small microservice system

The selected direction is a deliberately small set of independently
deployable services: Catalog, Retail Operations, Analytics and Import,
Forecasting, Assistant, and Authorization. Each service owns its
database/schema, credentials, SQLAlchemy models, and Alembic migrations. The
API Gateway routes public versioned REST endpoints; services communicate
over authenticated APIs and versioned RabbitMQ events. This choice reflects
the project direction, not a need demonstrated by one shop's current data
volume.

**Benefit:** Responsibilities and data ownership are explicit; forecasting,
imports, and other workloads can be deployed/scaled independently.

**Trade-off:** Network failures, eventual consistency, separate deployment
and monitoring, message retries, and schema coordination add real operational
cost. There is no cross-service database transaction or shared-table query.

Keep sales, purchase receipts, returns, wastage, and inventory movements
together in Retail Operations. A sale header, its lines, and stock movements
can then commit in one local PostgreSQL transaction. Avoid splitting services
by table merely to increase the service count.

### 2. Frontend and API

- Vite builds static frontend assets. React components are grouped by
  business feature; TypeScript contracts come from or are checked against
  each owning service's FastAPI OpenAPI.
- The API Gateway exposes the versioned public REST surface and routes to
  private FastAPI services. The UI never accesses data stores directly.
- Tailwind CSS supplies styling utilities. Keep design tokens and accessible
  reusable components in the frontend rather than embedding business rules
  in visual components.
- Deploy static files behind a CDN/HTTPS edge and API behind a protected
  HTTPS ingress. Prefer same-origin API routing to reduce CORS configuration.

### 3. Service-owned PostgreSQL, SQLAlchemy, and Alembic

- Each service's PostgreSQL database is authoritative for the data it owns:
  Catalog owns products/prices; Retail Operations owns operational
  transactions and stock; Analytics and Import own imported/analytical
  projections; Forecasting owns model/run metadata. Assistant has no direct
  business database access.
- SQLAlchemy is the persistence boundary within each service; application
  services control local transaction scope. Do not use ORM models as public
  API schemas or share ORM models across services.
- Alembic owns reviewed, ordered migrations per service. Back up before
  production changes; run each migration as a controlled release step, not
  concurrently from each replica.
- Use database constraints for stable invariants and services for rules that
  need cross-row/business context. Use stable external IDs and APIs/events
  instead of cross-service foreign keys. Keep exact numeric types for money
  and quantities.

The approved database design is a single relational model with cross-service
relationships. It must be partitioned, amended, and re-approved before
implementation; a shared PostgreSQL cluster may host isolated databases for
cost reasons, but service credentials must not cross those ownership
boundaries.

### 4. Redis and RabbitMQ are different tools

| Technology | Use | Do not use it for |
|---|---|---|
| Redis | Short-lived cache, rate-limit counters, ephemeral progress hints | Authoritative stock, audit history, or the only copy of a job |
| RabbitMQ | Durable task delivery, retries, dead-letter handling | Database transactions or permanent business records |
| PostgreSQL | Authoritative business state, imports, audit, durable outcomes | High-volume disposable cache reads if a measured cache is justified |

RabbitMQ messages can be redelivered. Consumers must be idempotent and
acknowledge only after durable processing. For database updates that must
publish a message, the owning service needs a transactional outbox and
consumers need inbox/deduplication state. Those tables are absent from the
approved database design and must be added to the relevant service schemas
before relying on reliable cross-service event delivery.

### 5. ML and assistant boundaries

- Use scikit-learn for preprocessing, evaluation, and reproducible model
  pipelines. Evaluate XGBoost against simple baselines; choose by validation
  evidence, not preference alone.
- Forecasting is an independently deployable service. Train/evaluate in its
  workers; expose lightweight inference through its API. Store versioned
  artifacts in encrypted private object storage.
- Forecasting obtains approved features through Analytics APIs or curated
  versioned events; it does not query Catalog, Retail Operations, or
  Analytics databases directly.
- Forecasting uses approved data; missing `units_sold` remains unknown and
  stockout-censored sales require careful treatment.
- LangGraph coordinates the Assistant Service. All tools call owning
  services through authenticated APIs using typed inputs and the signed-in
  user's permissions. No model gets database credentials or arbitrary SQL
  access.
- External LLM use is deferred. If a provider is later selected, approve data
  residency, retention, privacy, cost, and redaction rules before sending it
  business context.
- Per-service jobs/idempotency, outbox/inbox, and forecast-run persistence
  are approved requirements for the revised design but are not yet detailed
  in the service schemas. Add the necessary tables to the owning service.

### 6. Identity and access

Use AWS Cognito with Authorization Code + PKCE for sign-in. The dedicated
Authorization Service owns verified issuer/subject mapping, application
role grants, and role-to-permission mapping in its own database; it stores
no passwords. The gateway validates browser tokens and resolves permissions
through this service, then forwards a short-lived signed permission context.
Each FastAPI service validates that context and checks permissions on every
operation. Define context lifetime and revocation behavior before production.

The current database proposal's `app_users.password_hash` conflicts with
Cognito and must be removed. Revise the schema to put identity mapping and
role grants in the Authorization Service database. Do not duplicate
passwords or role-grant tables across business services.

Proposed minimum role families are owner/admin, manager, cashier, inventory
staff, and analyst. Exact abilities—especially refunds, price changes, and
stock adjustments—need business approval.

### 7. AWS and Kubernetes

**Selected platform:** AWS EKS for the independently deployed services.
Use managed AWS services where practical—private PostgreSQL (RDS), managed
Redis (ElastiCache), RabbitMQ through a managed RabbitMQ service if available
in the chosen region, private object storage for artifacts, and static
frontend delivery via CDN. Keep databases and brokers in private network
subnets; expose only HTTPS ingress through the gateway.

Deploy each service API and its workers as separate EKS workloads as needed,
with independent resource limits and service-scoped migrations. Use managed
PostgreSQL, Redis, and RabbitMQ rather than operating stateful clusters in
Kubernetes without a strong reason.

ECS/Fargate remains a lower-operations alternative, but it is not the
selected platform. EKS requires explicit cluster ownership, upgrades,
networking/policy, monitoring, recovery, and cost planning, especially for a
single-shop workload.

### 8. Delivery and supply chain

- GitHub Actions runs checks, builds immutable Docker images, and publishes
  them to a container registry.
- Use GitHub-to-AWS OIDC federation and short-lived credentials; do not put
  permanent AWS access keys in the repository.
- Protect production environments and require approvals for deployment and
  migrations.
- Scan dependencies and container images, pin production dependencies,
  separate environment configuration from secrets, and preserve deployment
  provenance.
- Keep development/test data separate from real-shop data. The current
  synthetic data is for engineering demonstrations, not proof of actual
  business accuracy.

## Beginner-friendly comparison

- **API Gateway** is the public reception desk; the owning **FastAPI service**
  checks each operation and applies its business rules.
- Each service's **PostgreSQL** database is the official ledger for its own
  data.
- **SQLAlchemy** is the typed way application code reads/writes the ledger;
  **Alembic** tracks how its structure changes over time.
- **Redis** is a fast scratchpad for replaceable answers.
- **RabbitMQ** is a reliable inbox for work that can happen later.
- **Microservices** are separate applications with separate data ownership;
  they coordinate over APIs and messages, so some read models update later
  and a network call can fail.
- **Docker** packages the application. **Kubernetes** runs and coordinates
  many such packages, but adds operational work.
- A **model** estimates demand; the database still records actual sales and
  stock.
- **OIDC** lets a trusted identity provider handle sign-in; API permissions
  still decide what a user may do.

## Approval questions

Architecture direction, Cognito, database-owned role grants through a
dedicated Authorization Service, EKS, and the need for service persistence
additions are approved. Before implementation, review the detailed
service-owned schema, exact role/permission matrix, and EKS operating plan.
External LLM use and assistant conversation storage remain deferred.
