# LankaBiz AI — Proposed Database Data Dictionary

This dictionary describes the proposed PostgreSQL schema in
[`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md). Catalog and Retail Operations
initial migrations now implement a service-owned subset; they have not been
applied to a database. Unless noted otherwise, timestamps for audit/creation
metadata are `timestamptz`; source business timestamps are local wall-clock
timestamps without an assumed timezone.

## Implemented physical-schema notes

The table details below describe the approved logical model. The first
implementation has the following explicit service-owned differences:

- Catalog owns `categories`, `products`, `product_prices`, and its own
  `audit_log`. It has no import-batch foreign keys yet. Its prices are
  `NUMERIC(14,2)`, keyed by `(product_id, valid_from)`.
- Retail Operations owns `suppliers`, `purchases`, `purchase_items`, and a
  separate `audit_log`. Purchase lines store `product_sku` as text, with no
  Catalog database foreign key. No supplier contact information is modeled.
- Each audit log stores `actor_subject`, action, entity type/key,
  before/after JSON, optional request ID, and creation time. The subject is
  the verified external identity; there is no cross-service user foreign key.
- `source_import_batch_id` and `source_row_number` are intentionally absent
  from the first service migrations pending an Analytics/Import-owned batch
  contract. See [`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md) for the complete
  partition rationale.

## Common conventions

- `bigint GENERATED ALWAYS AS IDENTITY` is an internal surrogate identifier.
- Source identifiers such as SKU and invoice numbers remain `text`.
- LKR amounts use `numeric(14,2)`; quantities use `numeric(14,3)`.
- `NULL` means unknown/not supplied; it is not interchangeable with zero.
- Optional `source_import_batch_id` points to `import_batches`; line-level
  historical imports also retain a one-based `source_row_number` when
  available.

## `categories`

**Purpose:** Shared category labels for product classification.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `category_id` | bigint identity | No | PK | Internal category key |
| `name` | text | No | UNIQUE | Category label from product data |
| `created_at` | timestamptz | No | Default `now()` | Creation time |
| `updated_at` | timestamptz | No | Default `now()` | Last update time |
| `source_import_batch_id` | uuid | Yes | FK | Batch that supplied category |

**Foreign keys:** `source_import_batch_id → import_batches.batch_id`.
**Indexes:** Unique `name`; `source_import_batch_id`.

## `products`

**Purpose:** Product catalogue and stock unit/reorder configuration.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `product_id` | bigint identity | No | PK | Internal product key |
| `sku` | text | No | UNIQUE | Source `product_id`, e.g. `RICE001` |
| `product_name` | text | No | Non-blank | Product display name |
| `category_id` | bigint | No | FK | Category reference |
| `unit_code` | text | No | `kg`, `packet`, or `each` | Selling/stock unit |
| `reorder_level` | numeric(14,3) | No | `>= 0` | Reorder threshold; owner confirmation required |
| `is_active` | boolean | No | Default `true` | Whether available for new operations |
| `created_at` | timestamptz | No | Default `now()` | Creation time |
| `updated_at` | timestamptz | No | Default `now()` | Last update time |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if imported |
| `source_row_number` | bigint | Yes | Positive if present | One-based source data row |

**Foreign keys:** `category_id → categories.category_id`.
`source_import_batch_id → import_batches.batch_id`.
**Constraints:** `(source_import_batch_id, source_row_number)` unique when
populated.
**Indexes:** Unique `sku` and source batch/row; `category_id`;
`source_import_batch_id`.

## `product_prices`

**Purpose:** Effective-dated cost and selling-price history.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `product_id` | bigint | No | PK part, FK | Product being priced |
| `valid_from` | date | No | PK part | First date price applies; source `effective_date` |
| `selling_price_lkr` | numeric(14,2) | No | `>= 0` | Selling price in LKR |
| `cost_price_lkr` | numeric(14,2) | No | `>= 0` | Cost price in LKR |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if imported |
| `source_row_number` | bigint | Yes | Positive if present | One-based source data row |

**Primary key:** `(product_id, valid_from)`.
**Foreign keys:** `product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Constraints:** `source_row_number` positive if present.
**Indexes:** PK; `valid_from`; `source_import_batch_id`.

## `suppliers`

**Purpose:** Supplier reference records.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `supplier_id` | bigint identity | No | PK | Internal supplier key |
| `supplier_code` | text | No | UNIQUE | Source `supplier_id`, e.g. `SUP001` |
| `supplier_name` | text | No | Non-blank | Supplier name |
| `usual_lead_time_days` | integer | No | `>= 0` | Usual lead time in days |
| `is_active` | boolean | No | Default `true` | Whether available for new purchasing |
| `created_at` | timestamptz | No | Default `now()` | Creation time |
| `updated_at` | timestamptz | No | Default `now()` | Last update time |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if imported |
| `source_row_number` | bigint | Yes | Positive if present | One-based source data row |

**Foreign keys:** `source_import_batch_id → import_batches.batch_id`.
**Constraints:** `(source_import_batch_id, source_row_number)` unique when
populated.
**Indexes:** Unique `supplier_code` and source batch/row;
`source_import_batch_id`.

## `sales`

**Purpose:** Invoice/sale header; one record per invoice.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `sale_id` | bigint identity | No | PK | Internal sale key |
| `invoice_number` | text | No | UNIQUE, non-blank for one shop | Source `invoice_id` |
| `sold_at` | timestamp without time zone | No | Local wall time | Combined source sale date and time |
| `created_by` | uuid | Yes | FK | User recording the sale |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if historical |
| `created_at` | timestamptz | No | Default `now()` | Record creation time |

**Foreign keys:** `created_by → app_users.user_id`;
`source_import_batch_id → import_batches.batch_id`.
**Indexes:** Unique `invoice_number`; `sold_at`; `created_by`;
`source_import_batch_id`.

## `sale_items`

**Purpose:** Product/quantity/price detail for each sale.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `sale_item_id` | bigint identity | No | PK | Internal sale-line key |
| `sale_id` | bigint | No | FK | Parent invoice |
| `line_number` | integer | No | `> 0`, unique within sale | Receipt order |
| `product_id` | bigint | No | FK | Product sold |
| `quantity` | numeric(14,3) | No | `> 0` | Quantity sold |
| `unit_price_lkr` | numeric(14,2) | No | `>= 0` | Price per unit at sale time |
| `discount_lkr` | numeric(14,2) | No | `>= 0`; no more than extended price | Line discount |
| `line_total_lkr` | numeric(14,2) | No | Generated | Rounded quantity × price − discount |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if historical |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Foreign keys:** `sale_id → sales.sale_id`; `product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Unique rules:** `(sale_id, line_number)` and `(sale_id, product_id)` for the
cleaned-data import rule; confirm the latter for live POS behavior.
`(sale_item_id, product_id)` supports product-consistent return/movement
foreign keys; source batch/row pair is unique.
**Indexes:** Unique keys including the source batch/row pair;
`(product_id, sale_id)`; `source_import_batch_id`.

## `purchases`

**Purpose:** Supplier receipt/purchase header for received goods.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `purchase_id` | bigint identity | No | PK | Internal purchase key |
| `supplier_id` | bigint | No | FK | Supplier for this receipt |
| `supplier_invoice_number` | text | No | Non-blank, unique per supplier | Source `purchase_invoice` |
| `received_on` | date | No |  | Source `purchase_date` |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if historical |
| `created_at` | timestamptz | No | Default `now()` | Record creation time |

**Foreign keys:** `supplier_id → suppliers.supplier_id`;
`source_import_batch_id → import_batches.batch_id`.
**Unique rule:** `(supplier_id, supplier_invoice_number)`.
**Indexes:** Unique key; `received_on`; `supplier_id`; `source_import_batch_id`.

## `purchase_items`

**Purpose:** Individual products actually received and their purchase cost.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `purchase_item_id` | bigint identity | No | PK | Internal purchase-line key |
| `purchase_id` | bigint | No | FK | Parent purchase |
| `product_id` | bigint | No | FK | Product received |
| `quantity_received` | numeric(14,3) | No | `> 0` | Received quantity |
| `unit_cost_lkr` | numeric(14,2) | No | `>= 0` | Cost per unit |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if historical |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Foreign keys:** `purchase_id → purchases.purchase_id`;
`product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Unique rules:** `(purchase_id, product_id)` and
`(purchase_item_id, product_id)`; source batch/row pair is unique.
**Indexes:** Unique indexes for all unique keys including the source
batch/row pair; `(product_id, purchase_id)`; `source_import_batch_id`.

## `returns`

**Purpose:** Product-level return/refund row. The source does not include a
separate return transaction ID.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `return_id` | bigint identity | No | PK | Internal return-row key |
| `returned_on` | date | No |  | Source `return_date` |
| `source_invoice_number` | text | No |  | Source `invoice_id`, retained verbatim |
| `sale_item_id` | bigint | Yes | Composite FK | Verified original sale line, if matched |
| `product_id` | bigint | No | FK | Returned product |
| `quantity` | numeric(14,3) | No | `> 0` | Quantity returned |
| `refund_lkr` | numeric(14,2) | No | `>= 0` | Refund amount |
| `reason` | text | No | Non-blank | Return reason |
| `restocked` | boolean | No |  | Whether returned quantity was restocked |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if historical |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Foreign keys:** `(sale_item_id, product_id) → sale_items(sale_item_id,
product_id)`; `product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Constraints:** `(return_id, product_id)` is unique for movement FKs;
source batch/row pair is unique.
**Indexes:** Unique `(return_id, product_id)` and source batch/row pair;
`returned_on`;
`(product_id, returned_on)`; partial
`sale_item_id`; `source_import_batch_id`.

## `wastage`

**Purpose:** Dated product wastage event/record.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `wastage_id` | bigint identity | No | PK | Internal wastage key |
| `wastage_date` | date | No |  | Source `wastage_date` |
| `product_id` | bigint | No | FK | Product wasted |
| `quantity` | numeric(14,3) | No | `> 0` | Wasted quantity |
| `reason` | text | No | Non-blank | Wastage reason |
| `source_import_batch_id` | uuid | Yes | FK | Import run, if historical |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Foreign keys:** `product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Constraints:** `(wastage_id, product_id)` is unique for movement FKs;
source batch/row pair is unique. Do not make repeated event values unique.
**Indexes:** Unique `(wastage_id, product_id)` and source batch/row pair;
`(product_id, wastage_date)`; `wastage_date`;
`source_import_batch_id`. No unique event-value key: the source has one exact
repeated row that needs review.

## `inventory_movements`

**Purpose:** Append-only signed stock-event ledger for live operations and
approved opening/adjustment entries.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `movement_id` | bigint identity | No | PK | Movement key |
| `product_id` | bigint | No | FK | Affected product |
| `occurred_at` | timestamp without time zone | No | Local wall time | Movement time |
| `movement_type` | text | No | Controlled values | Sale, receipt, return, wastage, opening, or adjustment |
| `quantity_delta` | numeric(14,3) | No | Signed | Positive adds stock; negative removes it |
| `sale_item_id` | bigint | Yes | FK, unique when non-NULL | Sale source line |
| `purchase_item_id` | bigint | Yes | FK, unique when non-NULL | Receipt source line |
| `return_id` | bigint | Yes | FK, unique when non-NULL | Restocked-return source |
| `wastage_id` | bigint | Yes | FK, unique when non-NULL | Wastage source |
| `note` | text | Yes | Required/non-blank for adjustment | Explanation for manual adjustment |
| `created_by` | uuid | Yes | FK | User/system actor |
| `created_at` | timestamptz | No | Default `now()` | Ledger insertion time |

**Foreign keys:** Product; optional sale item, purchase item, return, wastage,
and user references.
The source-item FKs include `product_id`, so a movement cannot point at a
sale/receipt/return/wastage record for a different product.
**Constraints:** Exactly the correct source FK for a sale/receipt/return/
wastage movement, or no source FK for opening/adjustment. Type-specific
quantity sign checks; no zero movement. No normal UPDATE/DELETE.
**Indexes:** `(product_id, occurred_at DESC)`; `occurred_at`; partial unique
indexes on each source FK; `created_by`.

## `daily_stock`

**Purpose:** Historical daily stock summary/snapshot imported from the
processed stock ledger.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `stock_date` | date | No | PK part | Source stock date |
| `product_id` | bigint | No | PK part, FK | Product |
| `opening_qty` | numeric(14,3) | No | `>= 0` | Opening balance |
| `received_qty` | numeric(14,3) | No | `>= 0` | Received quantity |
| `sold_qty` | numeric(14,3) | No | `>= 0` | Ledger sold quantity |
| `wastage_qty` | numeric(14,3) | No | `>= 0` | Wastage quantity |
| `closing_qty` | numeric(14,3) | No | `>= 0` | Closing balance |
| `returned_qty` | numeric(14,3) | No | `>= 0` | Restocked return quantity |
| `adjustment_qty` | numeric(14,3) | No | Signed | Stock-count adjustment |
| `source_import_batch_id` | uuid | Yes | FK | Import run |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Primary key:** `(stock_date, product_id)`.
**Foreign keys:** `product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Constraints:** `(source_import_batch_id, source_row_number)` unique when
populated.
**Constraint:** `closing_qty = opening_qty + received_qty + returned_qty -
sold_qty - wastage_qty + adjustment_qty`.
**Indexes:** PK; `(product_id, stock_date DESC)`; `source_import_batch_id`;
source batch/row unique index.

## `business_calendar`

**Purpose:** Historical calendar features. Calendar/holiday dates in source
documentation are approximate.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `calendar_date` | date | No | PK | Calendar date |
| `day_of_week` | text | No | Weekday name | Source weekday |
| `is_weekend` | boolean | No |  | Weekend indicator |
| `is_poya` | boolean | No |  | Poya indicator |
| `is_public_holiday` | boolean | No |  | Public holiday indicator |
| `holiday_name` | text | Yes |  | Blank source values become unknown/NULL |
| `is_shop_closed` | boolean | No |  | Source closure indicator |
| `source_import_batch_id` | uuid | Yes | FK | Import run |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Primary key:** `calendar_date`.
**Foreign keys:** `source_import_batch_id → import_batches.batch_id`.
**Constraints:** Weekday name in the seven expected names;
`(source_import_batch_id, source_row_number)` unique when populated.
**Indexes:** `(is_shop_closed, calendar_date)`;
`(is_public_holiday, calendar_date)`; `source_import_batch_id`; source
batch/row unique index.

## `daily_product_sales`

**Purpose:** Historical daily sales observations for forecasting, kept
separate from invoice line facts.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `sales_date` | date | No | PK part | Observation date |
| `product_id` | bigint | No | PK part, FK | Product |
| `units_sold` | numeric(14,3) | Yes | `>= 0` if present | Daily units; NULL means unknown |
| `stockout_flag` | boolean | No |  | Source stockout indicator |
| `shop_open` | boolean | No |  | Source open-day indicator |
| `source_import_batch_id` | uuid | Yes | FK | Import run |
| `source_row_number` | bigint | Yes | Positive if present | One-based CSV data row |

**Primary key:** `(sales_date, product_id)`.
**Foreign keys:** `product_id → products.product_id`;
`source_import_batch_id → import_batches.batch_id`.
**Constraints:** `units_sold IS NULL OR units_sold >= 0`;
`(source_import_batch_id, source_row_number)` unique when populated.
**Indexes:** PK; `(product_id, sales_date)`; partial
`sales_date WHERE stockout_flag`; `source_import_batch_id`; source batch/row
unique index.

## `app_users`

**Purpose:** Account identity for audit attribution; there is no user data in
the current CSVs.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `user_id` | uuid | No | PK | User key generated by application |
| `username` | text | No | UNIQUE | Login name |
| `password_hash` | text | No | Never plaintext | Password verifier |
| `is_active` | boolean | No | Default `true` | Account enabled state |
| `created_at` | timestamptz | No | Default `now()` | Creation time |
| `updated_at` | timestamptz | No | Default `now()` | Last update time |

**Foreign keys:** None. **Indexes:** Unique `username`.

## `audit_log`

**Purpose:** Append-only security/business audit record.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `audit_id` | bigint identity | No | PK | Audit event key |
| `occurred_at` | timestamptz | No | Default `now()` | Change time |
| `actor_user_id` | uuid | Yes | FK | User; NULL for system/pre-user actions |
| `entity_table` | text | No | Non-blank | Changed table/entity |
| `entity_key` | jsonb | No |  | PK value(s) of changed record |
| `action` | text | No | INSERT/UPDATE/DELETE | Operation |
| `old_values` | jsonb | Yes |  | Before image |
| `new_values` | jsonb | Yes |  | After image |
| `request_id` | uuid | Yes |  | Request/correlation ID |
| `source` | text | No | Non-blank | Application, import, or system |

**Foreign keys:** `actor_user_id → app_users.user_id`.
**Indexes:** `occurred_at DESC`; `(entity_table, occurred_at DESC)`;
`(actor_user_id, occurred_at DESC)`; optional GIN on `entity_key`.
Do not snapshot secrets or password hashes.

## `import_batches`

**Purpose:** Track historical import attempts and outcomes.

| Column | Type | Null? | Key / rule | Meaning |
|---|---|---|---|---|
| `batch_id` | uuid | No | PK | Import run key |
| `dataset_name` | text | No |  | Logical dataset, e.g. `sales` |
| `source_name` | text | No | Relative name only | Input file name |
| `file_sha256` | char(64) | No | 64 hex chars | Source content fingerprint |
| `transform_version` | text | No |  | Cleaning/import mapping version |
| `status` | text | No | running/completed/failed | Run state |
| `started_at` | timestamptz | No |  | Start time |
| `completed_at` | timestamptz | Yes | Not before start | End time |
| `rows_read` | bigint | No | `>= 0`, default 0 | Input row count |
| `rows_inserted` | bigint | No | `>= 0`, default 0 | Inserted row count |
| `rows_rejected` | bigint | No | `>= 0`, default 0 | Rejected row count |
| `started_by` | uuid | Yes | FK | User starting the import |
| `error_summary` | text | Yes |  | Visible failure/rejection summary |

**Foreign keys:** `started_by → app_users.user_id`.
**Constraints:** `UNIQUE (dataset_name, file_sha256, transform_version)`;
status in `running`, `completed`, `failed`; row counts non-negative;
completion time not earlier than start; dataset name, source name, and
transform version are non-blank.
**Indexes:** Unique `(dataset_name, file_sha256, transform_version)`;
`(dataset_name, started_at DESC)`; `file_sha256`;
`(started_by, started_at DESC)`.

## Source-to-table mapping

| Processed CSV | Target table(s) | Import interpretation |
|---|---|---|
| `products.csv` | `categories`, `products` | Extract distinct category labels; preserve source SKU |
| `price_history.csv` | `product_prices` | Effective-dated prices |
| `suppliers.csv` | `suppliers` | Preserve source supplier code |
| `sales.csv` | `sales`, `sale_items` | Group lines by invoice; preserve line prices and discounts |
| `purchases.csv` | `purchases`, `purchase_items` | Group by supplier invoice; date means received |
| `returns.csv` | `returns` | One imported return record per source line; match sale line only when verified |
| `wastage.csv` | `wastage` | Preserve source rows, including exact duplicate until reviewed |
| `daily_stock.csv` | `daily_stock` | Imported daily stock summary; not live movements |
| `daily_product_sales.csv` | `daily_product_sales` | Preserve missing quantities as NULL |
| `calendar.csv` | `business_calendar` | Approximate calendar features; blank holiday name as NULL |

## Approval gate

Schema implementation and migration generation remain paused until the user
approves the design decisions and open questions in
[`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md).
