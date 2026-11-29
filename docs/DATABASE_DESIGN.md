# LankaBiz AI — PostgreSQL Database Design

## Purpose and scope

This is the logical/physical schema for a **single-shop** retail management
system. Service-owned Catalog and Retail Operations migrations now define the
product, supplier and purchase-history tables described in the implementation
note below. No database was created and neither migration has been applied.

The approved dataset overview profiles the ten CSVs under
`lankabiz-ai/data/processed/`. The cleaning and source documentation adds
important context: the data is synthetic, intentionally contains test
defects in the raw exports, and is not evidence about a real shop. The schema
is a design for the requested single-shop system, not a claim that the
simulated records are real.

The cleaning report confirms that cleaned sale lines have unique
`(invoice_id, product_id)` pairs, that sale line totals reconcile, that
purchase receipts reconcile to the stock ledger, and that stock identity
checks pass. It also documents five unresolved sales-versus-ledger product
day discrepancies, two missing POS days, approximate holidays, and a
repeated exact wastage row. Those facts inform import and constraint
decisions below.

## Design choices

1. **Surrogate primary keys; preserve source identifiers.** Internal
   `bigint` identity keys (and UUIDs for users/import batches) provide stable
   references. Keep `RICE001`, `SUP001`, invoice numbers, and other source
   codes as unique text columns; do not cast identifiers to numbers or drop
   leading zeroes.
2. **Normalize repeating facts.** Categories, products, prices, suppliers,
   transaction headers, and transaction lines have separate tables.
   Transaction-time prices and costs stay on their line items; product price
   history stays in `product_prices`.
3. **Use exact numeric types.** LKR amounts use `numeric(14,2)`, not
   floating-point or PostgreSQL's locale-sensitive `money`. Quantities use
   `numeric(14,3)` to support the observed quarter-unit quantities and future
   finer measurements. Currency scale and business rounding should be
   confirmed before implementation.
4. **Separate events from snapshots.** `inventory_movements` is the
   append-only operational stock ledger. `daily_stock` stores the imported
   daily opening/movement/closing summary, keyed by product and date. Do not
   add imported sale, purchase, or wastage quantities to live inventory a
   second time when loading historical files.
5. **Keep unknown distinct from zero.** `daily_product_sales.units_sold` is
   nullable because the two missing POS dates are unknown. A known zero is
   stored as `0`, not `NULL`.
6. **Keep import, audit, and operational workflows separate.** Historical
   rows are loaded through an idempotent import path. They must not call the
   live checkout/receipt workflows that create stock movements or trigger
   notifications.
7. **Never infer an unverified relationship.** Returns keep their original
   invoice number; the link to `sale_items` is nullable until matched. The
   source profile does not validate every return invoice reference.

## Implemented service-owned schema partition

The first business-module implementation partitions the approved relational
design without sharing tables or creating cross-service foreign keys:

| Service | Implemented tables | Notes |
|---|---|---|
| Catalog | `categories`, `products`, `product_prices`, `audit_log` | Category/product/price IDs and constraints follow the approved model. Product SKU is immutable through the API. Price rows are effective-dated and append-only. |
| Retail Operations | `suppliers`, `purchases`, `purchase_items`, `audit_log` | Supplier/purchase tables live in Operations' own database. `purchase_items.product_sku` is a stable external Catalog identifier, not a foreign key. |

These initial migrations omit `source_import_batch_id` and
`source_row_number`: the Analytics and Import Service and its batch ownership
are not implemented yet, and a cross-database foreign key would violate the
service boundary. Audit entries store the verified external `actor_subject`
and before/after business values locally; they do not depend on a shared
`app_users` table.

No persistent `product_suppliers` association is created. The supplier-to-
product relation shown in the UI is derived from received purchase lines and
therefore represents recorded purchase history, not an approved preferred-
vendor contract. The initial purchase-history tables are empty until an
approved import/receipt workflow populates them.

The processed CSVs are explicitly documented as fictional synthetic demo
data, so they were not loaded as live shop records. Product reorder levels
remain editable configuration values; the earlier design still requires the
shop owner to confirm their operational meaning before inventory automation
uses them.

## Entities and relationships

See [`ER_DIAGRAM.md`](./ER_DIAGRAM.md) for the Mermaid diagram.

### One-to-many

- `categories` → `products`
- `products` → `product_prices`, `sale_items`, `purchase_items`, `returns`,
  `wastage`, `inventory_movements`, `daily_stock`, and
  `daily_product_sales`
- `sales` → `sale_items`
- `suppliers` → `purchases` → `purchase_items`
- `app_users` → records they create, audit entries, and import batches
- `import_batches` → imported rows that carry its optional batch reference

### Many-to-many

- Sales ↔ products, resolved by `sale_items`.
- Purchases ↔ products, resolved by `purchase_items`; suppliers are attached
  to purchase headers. Thus purchase history also relates suppliers to
  products.
- No persistent supplier-product agreement is evidenced. Add a
  `product_suppliers` association only if the business needs designated or
  preferred vendors independent of actual purchase history.

### One-to-one

The source datasets do not imply one-to-one relationships between core
entities. In live operations, a posted sale item, purchase item, restocked
return, or wastage row can have at most one corresponding inventory movement.
Partial unique indexes enforce that optional one-to-zero-or-one posting link.
Historical imports may have no such movement row, as explained under
historical data.

## Normalization and derived values

- **First normal form:** Each field holds one value (for example, one product
  per `sale_items` row); CSV invoice lines are not stored as comma-separated
  lists.
- **Second normal form:** Line facts such as quantity and unit price depend
  on the complete sale-item or purchase-item identity, not merely on the
  transaction header.
- **Third normal form:** Category names live once in `categories`; supplier
  details live once in `suppliers`; product attributes live in `products`.
  Price changes are separate dated rows, not repeated product columns.
- **Historical facts are snapshots:** Sale item prices, purchase item costs,
  and daily stock values remain recorded as they were for those events/dates.
  Do not recalculate old transactions from today's product price.
- `sale_items.line_total_lkr` is a generated value equal to rounded
  `quantity × unit_price_lkr − discount_lkr`. Invoice totals can be summed
  from the lines instead of maintained as a second, potentially inconsistent
  stored value.
- `daily_stock` and `daily_product_sales` deliberately retain imported
  summaries/observations for reconciliation and analytics. They are not
  substitutes for sale transactions or the operational inventory ledger.

## Tables

Types, keys, constraints, and indexes below are proposed. A PostgreSQL
primary key or unique constraint creates its supporting index. PostgreSQL
does **not** automatically index foreign-key columns, so lookup indexes are
listed explicitly where useful.

### `categories`

- **Purpose:** Normalized product category lookup. The CSV's category text
  becomes one category row referenced by multiple products.
- **Columns:** `category_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `name text NOT NULL`; `created_at timestamptz NOT NULL DEFAULT now()`;
  `updated_at timestamptz NOT NULL DEFAULT now()`; `source_import_batch_id
  uuid NULL`.
- **Primary key:** `category_id`.
- **Foreign keys:** `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (name)`; non-blank trimmed name. Category labels
  are imported from the cleaned product file, not guessed in schema code.
- **Indexes:** Unique index on `name` (from the unique constraint);
  `source_import_batch_id`.

### `products`

- **Purpose:** Product master for catalogue, sales, purchases, and stock.
- **Columns:** `product_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `sku text NOT NULL` (source `product_id`, e.g. `RICE001`);
  `product_name text NOT NULL`; `category_id bigint NOT NULL`;
  `unit_code text NOT NULL`; `reorder_level numeric(14,3) NOT NULL`;
  `is_active boolean NOT NULL DEFAULT true`; `created_at timestamptz NOT NULL
  DEFAULT now()`; `updated_at timestamptz NOT NULL DEFAULT now()`;
  `source_import_batch_id uuid NULL`; `source_row_number bigint NULL`.
- **Primary key:** `product_id`.
- **Foreign keys:** `category_id → categories.category_id`.
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (sku)`; `unit_code IN ('kg', 'packet', 'each')`
  based on the documented cleaned data; `reorder_level >= 0`; non-blank SKU
  and product name. Deactivate rather than delete products referenced by
  history. The supplied `reorder_level` is documented as derived and needs
  owner confirmation before operational use. Source row number, when
  present, is positive; `(source_import_batch_id, source_row_number)` is
  unique.
- **Indexes:** Unique indexes on `sku` and source batch/row; index on
  `category_id`; `source_import_batch_id`.

### `product_prices`

- **Purpose:** Effective-dated selling and cost prices. The product master
  does not duplicate its latest price.
- **Columns:** `product_id bigint NOT NULL`; `valid_from date NOT NULL`
  (source `effective_date`); `selling_price_lkr numeric(14,2) NOT NULL`;
  `cost_price_lkr numeric(14,2) NOT NULL`; `source_import_batch_id uuid
  NULL`; `source_row_number bigint NULL`.
- **Primary key:** `(product_id, valid_from)`.
- **Foreign keys:** `product_id → products.product_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** Prices must be non-negative. One price record per product
  per effective date. If populated, the batch row number is positive.
  The latest effective date at or before a transaction date determines the
  reference price; transaction line prices remain unchanged.
- **Indexes:** Primary-key index supports product/date as-of lookups; index
  on `valid_from` for date-range reporting; index on
  `source_import_batch_id`.

### `suppliers`

- **Purpose:** Supplier master information.
- **Columns:** `supplier_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `supplier_code text NOT NULL` (source `supplier_id`, e.g. `SUP001`);
  `supplier_name text NOT NULL`; `usual_lead_time_days integer NOT NULL`;
  `is_active boolean NOT NULL DEFAULT true`; `created_at timestamptz NOT NULL
  DEFAULT now()`; `updated_at timestamptz NOT NULL DEFAULT now()`;
  `source_import_batch_id uuid NULL`; `source_row_number bigint NULL`.
- **Primary key:** `supplier_id`.
- **Foreign keys:** `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (supplier_code)`; `usual_lead_time_days >= 0`;
  non-blank code and name. The sample supplier names are documented as
  fictional. Source row number, when present, is positive;
  `(source_import_batch_id, source_row_number)` is unique.
- **Indexes:** Unique indexes on `supplier_code` and source batch/row;
  `source_import_batch_id`.

### `sales`

- **Purpose:** Sale/receipt header, one row per invoice.
- **Columns:** `sale_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `invoice_number text NOT NULL` (source `invoice_id`);
  `sold_at timestamp without time zone NOT NULL` (combine `sale_date` and
  `sale_time`; the source does not supply a timezone);
  `created_by uuid NULL`; `source_import_batch_id uuid NULL`;
  `created_at timestamptz NOT NULL DEFAULT now()`.
- **Primary key:** `sale_id`.
- **Foreign keys:** `created_by → app_users.user_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (invoice_number)` for this single-shop schema;
  invoice number is non-blank.
  Importer must group sale lines with the same invoice number into one
  header. A void/cancellation workflow is not evidenced in the CSVs and needs
  a separate reversal policy before implementation; do not delete posted
  history.
- **Indexes:** Unique index on `invoice_number`; index on `sold_at`;
  indexes on `created_by` and `source_import_batch_id`.

### `sale_items`

- **Purpose:** Product-level sale lines, preserving quantity and the actual
  transaction price/discount.
- **Columns:** `sale_item_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `sale_id bigint NOT NULL`; `line_number integer NOT NULL`;
  `product_id bigint NOT NULL`; `quantity numeric(14,3) NOT NULL`;
  `unit_price_lkr numeric(14,2) NOT NULL`; `discount_lkr numeric(14,2) NOT
  NULL DEFAULT 0`; `line_total_lkr numeric(14,2) GENERATED ALWAYS AS
  (round(quantity * unit_price_lkr - discount_lkr, 2)) STORED`;
  `source_import_batch_id uuid NULL`; `source_row_number bigint NULL`.
- **Primary key:** `sale_item_id`.
- **Foreign keys:** `sale_id → sales.sale_id`; `product_id →
  products.product_id`; `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (sale_id, line_number)` and
  `UNIQUE (sale_id, product_id)`; also `UNIQUE (sale_item_id, product_id)`
  to support product-consistent return/movement foreign keys. The
  `(sale_id, product_id)` constraint matches the cleaned export's documented
  `(invoice_id, product_id)` key; confirm before live checkout if the POS
  must allow the same SKU on multiple separate lines. Imported source row
  pairs `(source_import_batch_id, source_row_number)` are unique.
  `line_number > 0`; `quantity > 0`; `unit_price_lkr >= 0`;
  `discount_lkr >= 0` and no greater
  than the rounded extended price. Source row number, when present, is
  positive. Import validation compares source `line_total_lkr` with the
  generated value.
- **Indexes:** Unique indexes for line identity, invoice/product identity,
  sale-item/product references, and source batch/row idempotency; index on
  `(product_id, sale_id)` for product history; index on
  `source_import_batch_id`.

### `purchases`

- **Purpose:** Received supplier purchase header. The cleaned purchase date
  represents receipt; pending, not-yet-received orders were excluded from the
  source file.
- **Columns:** `purchase_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `supplier_id bigint NOT NULL`; `supplier_invoice_number text NOT NULL`
  (source `purchase_invoice`); `received_on date NOT NULL`
  (source `purchase_date`); `source_import_batch_id uuid NULL`;
  `created_at timestamptz NOT NULL DEFAULT now()`.
- **Primary key:** `purchase_id`.
- **Foreign keys:** `supplier_id → suppliers.supplier_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (supplier_id, supplier_invoice_number)`;
  supplier invoice number is non-blank. The
  import idempotency key for lines is `(purchase_id, product_id)`. Do not
  interpret the absence of pending rows as evidence there are no outstanding
  orders.
- **Indexes:** Unique index on `(supplier_id, supplier_invoice_number)`;
  indexes on `(received_on)` and `supplier_id`; index on
  `source_import_batch_id`.

### `purchase_items`

- **Purpose:** Product quantities actually received and their unit costs.
- **Columns:** `purchase_item_id bigint GENERATED ALWAYS AS IDENTITY NOT
  NULL`; `purchase_id bigint NOT NULL`; `product_id bigint NOT NULL`;
  `quantity_received numeric(14,3) NOT NULL`; `unit_cost_lkr numeric(14,2)
  NOT NULL`; `source_import_batch_id uuid NULL`; `source_row_number bigint
  NULL`.
- **Primary key:** `purchase_item_id`.
- **Foreign keys:** `purchase_id → purchases.purchase_id`;
  `product_id → products.product_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (purchase_id, product_id)` matching the
  documented cleaned import key; `UNIQUE (purchase_item_id, product_id)` to
  support product-consistent movement references; `quantity_received > 0`;
  `unit_cost_lkr >= 0`; source row number, when present, is positive;
  `(source_import_batch_id, source_row_number)` is unique.
- **Indexes:** Unique indexes for purchase/product identity,
  purchase-item/product references, and source batch/row idempotency; index
  on `(product_id, purchase_id)`; index on `source_import_batch_id`.

### `returns`

- **Purpose:** One product-level customer return/refund record. The source
  has no distinct return number or return-header grouping key, so rows are
  not artificially grouped into return transactions.
- **Columns:** `return_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `returned_on date NOT NULL` (source `return_date`);
  `source_invoice_number text NOT NULL` (source `invoice_id`);
  `sale_item_id bigint NULL` (set only when a source line is verified);
  `product_id bigint NOT NULL`; `quantity numeric(14,3) NOT NULL`;
  `refund_lkr numeric(14,2) NOT NULL`; `reason text NOT NULL`;
  `restocked boolean NOT NULL`; `source_import_batch_id uuid NULL`;
  `source_row_number bigint NULL`.
- **Primary key:** `return_id`.
- **Foreign keys:** `(sale_item_id, product_id) → sale_items(sale_item_id,
  product_id)`; `product_id → products.product_id`;
  `source_import_batch_id → import_batches.batch_id`. A NULL
  `sale_item_id` preserves unverified source references without inventing a
  match; keep `source_invoice_number` for review.
- **Constraints:** `UNIQUE (return_id, product_id)` for
  product-consistent movement references; `(source_import_batch_id,
  source_row_number)` is unique; `quantity > 0`; `refund_lkr >= 0`; non-blank source
  invoice and reason; positive source row number when present. Do not make
  identical return records unique: repeated identical events may be
  legitimate and the source has one duplicate concern in wastage, not returns.
- **Indexes:** Unique index on `(return_id, product_id)`; `(returned_on)`;
  `(product_id, returned_on)`; partial index on
  `sale_item_id WHERE sale_item_id IS NOT NULL`; unique source batch/row
  index; index on
  `source_import_batch_id`.

### `wastage`

- **Purpose:** A product quantity recorded as discarded/lost, with date and
  reason.
- **Columns:** `wastage_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `wastage_date date NOT NULL`; `product_id bigint NOT NULL`;
  `quantity numeric(14,3) NOT NULL`; `reason text NOT NULL`;
  `source_import_batch_id uuid NULL`; `source_row_number bigint NULL`.
- **Primary key:** `wastage_id`.
- **Foreign keys:** `product_id → products.product_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `UNIQUE (wastage_id, product_id)` for product-consistent
  movement references; `(source_import_batch_id, source_row_number)` is
  unique; `quantity > 0`; non-blank reason; positive source row number when
  present. Do not add a unique key on date/product/quantity/reason:
  the processed file contains an exact repeated row, and deleting either
  occurrence without human review could discard a real event.
- **Indexes:** Unique index on `(wastage_id, product_id)`;
  `(product_id, wastage_date)`; `(wastage_date)`; index on
  `source_import_batch_id`; unique source batch/row index.

### `inventory_movements`

- **Purpose:** Append-only, signed quantity ledger for stock changes made by
  live business operations and approved opening/adjustment entries.
- **Columns:** `movement_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `product_id bigint NOT NULL`; `occurred_at timestamp without time zone NOT
  NULL`; `movement_type text NOT NULL`; `quantity_delta numeric(14,3) NOT
  NULL`; nullable `sale_item_id bigint`, `purchase_item_id bigint`,
  `return_id bigint`, `wastage_id bigint`; `note text NULL`;
  `created_by uuid NULL`; `created_at timestamptz NOT NULL DEFAULT now()`.
- **Primary key:** `movement_id`.
- **Foreign keys:** `product_id → products.product_id`;
  `(sale_item_id, product_id) → sale_items(sale_item_id, product_id)`;
  `(purchase_item_id, product_id) → purchase_items(purchase_item_id,
  product_id)`; `(return_id, product_id) → returns(return_id, product_id)`;
  `(wastage_id, product_id) → wastage(wastage_id, product_id)`;
  `created_by → app_users.user_id`.
- **Constraints:** Type is `sale`, `purchase_receipt`, `customer_return`,
  `wastage`, `opening_balance`, or `adjustment`. Sales/wastage deltas are
  negative; receipt/restocked-return deltas are positive; adjustments may be
  positive or negative; opening balance is non-negative. A CHECK requires
  exactly the matching source FK for sale/receipt/return/wastage movements,
  and no source FK for opening/adjustment. A manual adjustment requires a
  non-blank note. A restocked return alone creates a positive return
  movement. Movement rows are never edited/deleted through normal
  application paths; correct mistakes with compensating entries.
- **Indexes:** `(product_id, occurred_at DESC)` for stock history;
  `(occurred_at)` for time reports; partial unique indexes on each non-NULL
  source FK to enforce at most one movement per source line; index on
  `created_by`.

### `daily_stock`

- **Purpose:** Imported daily stock ledger summary/snapshot for reconciliation
  and historical reporting. It is not a second live event ledger.
- **Columns:** `stock_date date NOT NULL`; `product_id bigint NOT NULL`;
  `opening_qty numeric(14,3) NOT NULL`; `received_qty numeric(14,3) NOT NULL`;
  `sold_qty numeric(14,3) NOT NULL`; `wastage_qty numeric(14,3) NOT NULL`;
  `closing_qty numeric(14,3) NOT NULL`; `returned_qty numeric(14,3) NOT NULL`;
  `adjustment_qty numeric(14,3) NOT NULL`; `source_import_batch_id uuid
  NULL`; `source_row_number bigint NULL`.
- **Primary key:** `(stock_date, product_id)`.
- **Foreign keys:** `product_id → products.product_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** All quantities except `adjustment_qty` are non-negative;
  `closing_qty = opening_qty + received_qty + returned_qty - sold_qty -
  wastage_qty + adjustment_qty`; closing stock must be non-negative.
  `(source_import_batch_id, source_row_number)` is unique. Source row number,
  when present, is positive. Do not silently coerce
  reconciliation discrepancies into this table.
- **Indexes:** Primary key supports product/day lookups; index on
  `(product_id, stock_date DESC)`; index on `source_import_batch_id`; unique
  source batch/row index.

### `business_calendar`

- **Purpose:** Imported calendar attributes for reporting and forecasting;
  holidays are approximate in the source documentation.
- **Columns:** `calendar_date date NOT NULL`; `day_of_week text NOT NULL`;
  `is_weekend boolean NOT NULL`; `is_poya boolean NOT NULL`;
  `is_public_holiday boolean NOT NULL`; `holiday_name text NULL`;
  `is_shop_closed boolean NOT NULL`; `source_import_batch_id uuid NULL`;
  `source_row_number bigint NULL`.
- **Primary key:** `calendar_date`.
- **Foreign keys:** `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `day_of_week` is one of the seven English weekday names;
  `(source_import_batch_id, source_row_number)` is unique; positive source row
  number when present. Import a blank holiday name as
  `NULL`, but do not assume it means a confirmed non-holiday. Extend this
  dimension ahead of any future reporting period.
- **Indexes:** `(is_shop_closed, calendar_date)` for operating-day reporting;
  `(is_public_holiday, calendar_date)`; index on `source_import_batch_id`;
  unique source batch/row index.

### `daily_product_sales`

- **Purpose:** Imported daily product observation table for forecasting and
  stockout-aware analysis. It is analytical data, not a transaction source.
- **Columns:** `sales_date date NOT NULL`; `product_id bigint NOT NULL`;
  `units_sold numeric(14,3) NULL`; `stockout_flag boolean NOT NULL`;
  `shop_open boolean NOT NULL`; `source_import_batch_id uuid NULL`;
  `source_row_number bigint NULL`.
- **Primary key:** `(sales_date, product_id)`.
- **Foreign keys:** `product_id → products.product_id`;
  `source_import_batch_id → import_batches.batch_id`.
- **Constraints:** `units_sold IS NULL OR units_sold >= 0`; positive source
  row number when present; `(source_import_batch_id, source_row_number)` is
  unique. Preserve the 147 blank product values on each
  missing POS date as NULL. Never fill them with zero as a routine import
  default.
- **Indexes:** Primary key supports date/product lookups; index on
  `(product_id, sales_date)`; partial index on `sales_date WHERE stockout_flag`;
  index on `source_import_batch_id`; unique source batch/row index.

### `app_users`

- **Purpose:** Application accounts used to attribute operational writes,
  audit events, and import jobs. No user records are present in the datasets.
- **Columns:** `user_id uuid NOT NULL` (generated by the application);
  `username text NOT NULL`; `password_hash text NOT NULL`;
  `is_active boolean NOT NULL DEFAULT true`; `created_at timestamptz NOT NULL
  DEFAULT now()`; `updated_at timestamptz NOT NULL DEFAULT now()`.
- **Primary key:** `user_id`.
- **Foreign keys:** None.
- **Constraints:** `UNIQUE (username)`; non-blank username and password hash.
  Store only a modern password hash, never a plaintext password. Authentication
  policy/roles are outside this data-model scope.
- **Indexes:** Unique index on `username`.

### `audit_log`

- **Purpose:** Append-only record of who changed which entity, when, and the
  before/after values needed for investigation.
- **Columns:** `audit_id bigint GENERATED ALWAYS AS IDENTITY NOT NULL`;
  `occurred_at timestamptz NOT NULL DEFAULT now()`; `actor_user_id uuid NULL`;
  `entity_table text NOT NULL`; `entity_key jsonb NOT NULL`;
  `action text NOT NULL`; `old_values jsonb NULL`; `new_values jsonb NULL`;
  `request_id uuid NULL`; `source text NOT NULL`.
- **Primary key:** `audit_id`.
- **Foreign keys:** `actor_user_id → app_users.user_id` (nullable for system
  or pre-user imports).
- **Constraints:** Action is `INSERT`, `UPDATE`, or `DELETE`; entity and
  source are non-blank. Insert has no old values; delete has no new values.
  This table intentionally has no FK to every target table because the
  entity key is polymorphic. Redact secrets and sensitive authentication
  material from JSON snapshots. Restrict UPDATE/DELETE privileges; audit
  corrections must themselves be auditable.
- **Indexes:** `(occurred_at DESC)`; `(entity_table, occurred_at DESC)`;
  `(actor_user_id, occurred_at DESC)`; optional GIN index on `entity_key` if
  JSON key searches are needed.

### `import_batches`

- **Purpose:** Register each historical/import run, source file, transformation
  version, counts, outcome, and initiating user. This provides traceability
  without pretending historical rows were live transactions.
- **Columns:** `batch_id uuid NOT NULL` (generated by importer);
  `dataset_name text NOT NULL`; `source_name text NOT NULL` (relative file
  name, not an absolute machine path); `file_sha256 char(64) NOT NULL`;
  `transform_version text NOT NULL`; `status text NOT NULL`;
  `started_at timestamptz NOT NULL`; `completed_at timestamptz NULL`;
  `rows_read bigint NOT NULL DEFAULT 0`; `rows_inserted bigint NOT NULL
  DEFAULT 0`; `rows_rejected bigint NOT NULL DEFAULT 0`;
  `started_by uuid NULL`; `error_summary text NULL`.
- **Primary key:** `batch_id`.
- **Foreign keys:** `started_by → app_users.user_id`.
- **Constraints:** `UNIQUE (dataset_name, file_sha256, transform_version)`;
  status is `running`, `completed`, or `failed`; counts are
  non-negative; `completed_at` cannot precede `started_at`; file hash must
  contain 64 hexadecimal characters; dataset, source name, and transform
  version are non-blank. Reuse/resume the matching batch for the
  same dataset, file content, and transformation version; record retries in
  audit history. A changed transformation version requires an explicit
  reprocessing/reconciliation decision.
- **Indexes:** Unique `(dataset_name, file_sha256, transform_version)`;
  `(dataset_name, started_at DESC)`; `(file_sha256)`;
  `(started_by, started_at DESC)`.

## Historical import plan

Import the **cleaned processed files**, not the deliberately dirty originals,
as historical data:

- `daily_product_sales.csv` has 147 blank `units_sold` values on each of
  2026-03-09 and 2026-07-22 (294 total); preserve these as unknown/NULL. The
  cleaning report says the stock ledger shows trading on both dates, so the
  blanks must not be changed to observed zero sales.
- Master/reference history: `products.csv`, `suppliers.csv`,
  `price_history.csv`, and `calendar.csv`.
- Historical transactions: group `sales.csv` lines into `sales` plus
  `sale_items`; group `purchases.csv` lines into `purchases` plus
  `purchase_items`; load `returns.csv` into `returns`; load `wastage.csv`
  into `wastage`.
- Historical stock/analytics: load `daily_stock.csv` into `daily_stock` and
  `daily_product_sales.csv` into `daily_product_sales`.
- Record each file/run in `import_batches`; retain original source files and
  cleaning logs outside the operational transaction workflow.

Use the documented natural idempotency keys for source imports:
`(invoice_number, product)` for sale lines,
`(supplier, supplier_invoice_number, product)` for purchase lines, and
`(date, product)` for daily stock. In the relational schema, these map to
surrogate-key FKs plus unique constraints described above. Keep source row
numbers for line-level imports so repeated identical records can be
distinguished. Reuse/resume the import batch identified by dataset,
content hash, and transformation version; each line-level source row is
unique within that batch. The repeated wastage row must be retained or
explicitly quarantined for human review; do not discard it merely by
adding a broad uniqueness constraint.

Historical imports must not call sale/receipt/return posting services and
must not double-post inventory movements. Import daily stock snapshots as
snapshots. The five documented sales-vs-ledger discrepancies need a reviewed
resolution policy before any historical movement reconstruction. At go-live,
seed the operational ledger with an approved opening balance, then create
one movement for each new stock-affecting business event in the same
database transaction as its source record. Import failure/rejections must
be visible in the batch result; do not silently substitute zero or drop rows.

## Audit and operational integrity

- Use database transactions to write a sale header, its lines, and stock
  movements atomically. Apply a unique idempotency/reference key before
  retrying a request so a network retry cannot deduct stock twice.
- Treat stock movements as append-only. Adjustments and corrections are new
  signed movements with an explanatory note, not edits to history.
- Maintain an `audit_log` using database triggers or a trusted service layer
  for changes to products, prices, suppliers, sales, purchases, returns,
  wastage, stock movements, and user permissions. Ensure the actor identity
  is set by trusted server-side code in the same transaction.
- Keep operational permissions separate: application users should not be
  able to edit/delete audit history or rewrite posted ledger events.
- Indexes accelerate common reads but add storage/write cost; start with the
  indexes listed per table and validate them against real query patterns.

## Future multi-shop support

Do not add a `shops` table or `shop_id` to this first single-shop schema.
Stable surrogate IDs and preserved business codes make a later migration
possible. Before enabling multiple shops:

1. Add a `shops` table and a non-null `shop_id` to shop-owned records:
   sales, purchases, inventory movements, stock snapshots, returns, wastage,
   and shop-specific calendar/price settings.
2. Change business-key uniqueness to include the shop where identifiers are
   only locally unique (for example, `(shop_id, invoice_number)`).
3. Decide whether product catalogue/categories are global or shop-specific;
   decide whether prices, reorder levels, and supplier relationships are
   global or per shop.
4. Include `shop_id` in authorization checks, audit context, and all
   inventory queries. A future store must not see another store's stock.
5. Backfill the initial shop ID through an explicit migration and verify
   every FK and unique constraint before deployment.

## Concepts in LankaBiz AI terms

- A **table** is one kind of thing or event: `products` stores product facts,
  while `sale_items` stores the products/quantities on invoices.
- A **primary key (PK)** uniquely identifies a row. `sale_id` identifies one
  sale even if an invoice number format later changes.
- A **foreign key (FK)** requires a referenced row to exist. A product in
  `sale_items` must exist in `products`; a misspelled or unknown product is
  rejected for review rather than silently creating a new product.
- A **unique constraint** prevents business duplicates. `invoice_number` is
  unique for this one shop; a line key prevents re-importing the same
  invoice/product line.
- A **one-to-many relationship** means one parent has many child rows: one
  invoice has multiple `sale_items`.
- A **many-to-many relationship** is implemented through a linking table:
  many products appear on many sales, with `sale_items` holding quantity and
  price for each sale/product pair.
- **Normalization** avoids repeating and conflicting facts. A supplier's
  name belongs once in `suppliers`, not copied into every purchase item.
- A **constraint** is a rule the database enforces: sale quantity must be
  positive; a daily stock balance must satisfy the documented stock equation.
- The unit-specific rule that `packet`/`each` quantities are whole numbers
  depends on the referenced product; enforce it in the trusted application
  service or a carefully designed trigger, not a row-local CHECK.
- An **index** is a lookup structure, like an index in a book. An index on
  `sale_items.product_id` helps find a product's sales; it does not replace
  the FK that checks product existence.
- A **transaction** groups related writes so they succeed or fail together.
  For LankaBiz AI, saving a sale and deducting its stock must be atomic.
- An **audit log** records who changed important records. If a reorder level
  changes, the audit entry should identify the actor and old/new values.
- **Historical import** is different from a live sale. Loading an old invoice
  must preserve it without charging the customer again or reducing today's
  stock a second time.

## Decisions to confirm before implementation

- Confirm whether repeated SKU lines in a live invoice should be prohibited
  or supported; the cleaned export has one product per invoice.
- Confirm business rounding, quantity precision, allowable units, price
  effective-date semantics, and how local sale time/timezone should be
  represented.
- Decide how unmatched return invoice references and the duplicate wastage
  row are reviewed and retained.
- Decide the go-live stock cutover date and approved opening balance.
- Decide user roles, retention period, and audit-log access policy.
- Confirm whether the synthetic data is for demonstration/testing only; it
  must not be presented as evidence about real shop performance.

Implementation remains paused until this design is approved.
