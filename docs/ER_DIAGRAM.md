# LankaBiz AI — Proposed Entity-Relationship Diagram

This is a logical design proposal for one shop. It is based on the approved
dataset profile and the repository's cleaning and source documentation. Those
documents identify the current dataset as synthetic, not real shop data.

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : classifies
    PRODUCTS ||--o{ PRODUCT_PRICES : has_price_history

    SUPPLIERS ||--o{ PURCHASES : supplies
    PURCHASES ||--|{ PURCHASE_ITEMS : contains
    PRODUCTS ||--o{ PURCHASE_ITEMS : purchased_as

    SALES ||--|{ SALE_ITEMS : contains
    PRODUCTS ||--o{ SALE_ITEMS : sold_as

    SALE_ITEMS ||--o{ RETURNS : may_be_returned
    PRODUCTS ||--o{ RETURNS : returned_product
    PRODUCTS ||--o{ WASTAGE : wasted_product

    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : changes_stock
    SALE_ITEMS o|--o| INVENTORY_MOVEMENTS : sale_movement
    PURCHASE_ITEMS o|--o| INVENTORY_MOVEMENTS : receipt_movement
    RETURNS o|--o| INVENTORY_MOVEMENTS : restock_movement
    WASTAGE o|--o| INVENTORY_MOVEMENTS : wastage_movement

    PRODUCTS ||--o{ DAILY_STOCK : daily_balance
    PRODUCTS ||--o{ DAILY_PRODUCT_SALES : daily_observation

    APP_USERS o|--o{ SALES : records
    APP_USERS o|--o{ INVENTORY_MOVEMENTS : records
    APP_USERS o|--o{ AUDIT_LOG : performs
    APP_USERS o|--o{ IMPORT_BATCHES : starts

    IMPORT_BATCHES o|--o{ SALES : imports
    IMPORT_BATCHES o|--o{ SALE_ITEMS : imports
    IMPORT_BATCHES o|--o{ PURCHASES : imports
    IMPORT_BATCHES o|--o{ PURCHASE_ITEMS : imports
    IMPORT_BATCHES o|--o{ RETURNS : imports
    IMPORT_BATCHES o|--o{ WASTAGE : imports
    IMPORT_BATCHES o|--o{ DAILY_STOCK : imports
    IMPORT_BATCHES o|--o{ DAILY_PRODUCT_SALES : imports
    IMPORT_BATCHES o|--o{ PRODUCT_PRICES : imports
    IMPORT_BATCHES o|--o{ BUSINESS_CALENDAR : imports

    CATEGORIES {
        bigint category_id PK
        text name UK
    }
    PRODUCTS {
        bigint product_id PK
        text sku UK
        bigint category_id FK
        text product_name
        text unit_code
        numeric reorder_level
    }
    PRODUCT_PRICES {
        bigint product_id PK, FK
        date valid_from PK
        numeric selling_price_lkr
        numeric cost_price_lkr
    }
    SUPPLIERS {
        bigint supplier_id PK
        text supplier_code UK
        text supplier_name
        integer usual_lead_time_days
    }
    SALES {
        bigint sale_id PK
        text invoice_number UK
        timestamp sold_at
        bigint created_by FK
    }
    SALE_ITEMS {
        bigint sale_item_id PK
        bigint sale_id FK
        bigint product_id FK
        numeric quantity
        numeric unit_price_lkr
        numeric discount_lkr
    }
    PURCHASES {
        bigint purchase_id PK
        bigint supplier_id FK
        text supplier_invoice_number
        date received_on
    }
    PURCHASE_ITEMS {
        bigint purchase_item_id PK
        bigint purchase_id FK
        bigint product_id FK
        numeric quantity_received
        numeric unit_cost_lkr
    }
    RETURNS {
        bigint return_id PK
        bigint sale_item_id FK
        bigint product_id FK
        text source_invoice_number
        numeric quantity
        numeric refund_lkr
        boolean restocked
    }
    WASTAGE {
        bigint wastage_id PK
        bigint product_id FK
        date wastage_date
        numeric quantity
        text reason
    }
    INVENTORY_MOVEMENTS {
        bigint movement_id PK
        bigint product_id FK
        bigint sale_item_id FK
        bigint purchase_item_id FK
        bigint return_id FK
        bigint wastage_id FK
        numeric quantity_delta
    }
    DAILY_STOCK {
        date stock_date PK
        bigint product_id PK, FK
        numeric opening_qty
        numeric closing_qty
    }
    BUSINESS_CALENDAR {
        date calendar_date PK
        boolean is_shop_closed
        text holiday_name
    }
    DAILY_PRODUCT_SALES {
        date sales_date PK
        bigint product_id PK, FK
        numeric units_sold
        boolean stockout_flag
        boolean shop_open
    }
    APP_USERS {
        uuid user_id PK
        text username UK
        text password_hash
    }
    AUDIT_LOG {
        bigint audit_id PK
        uuid actor_user_id FK
        text entity_table
        jsonb entity_key
        text action
        jsonb old_values
        jsonb new_values
    }
    IMPORT_BATCHES {
        uuid batch_id PK
        text dataset_name
        text source_name
        char file_sha256
        text status
    }
```

## Relationship notes

- One category can classify many products; each product has one category.
- One sale has one or more sale items. Each sale item belongs to one sale and
  one product. This models the many-to-many relationship between sales and
  products through `sale_items`.
- One supplier can appear on many purchase headers. Each purchase has one or
  more purchase items; each item identifies a product. Across purchase
  history, suppliers and products are many-to-many through purchases and
  `purchase_items`.
- One sale item may have zero or more return records because returns can be
  partial or repeated. A return is linked to its source sale item only when
  that relationship has been verified; the original invoice text is retained
  for imported rows.
- A product can have many prices over time, daily stock snapshots, daily
  sales observations, wastage records, and inventory movements.
- Calendar dates are joined to sales, purchases, returns, wastage, stock, and
  daily observations by date for reporting. This is intentionally a logical
  reporting join rather than an enforced FK, so a missing calendar date
  cannot block an operational transaction.
- An operational sale item, purchase item, restocked return, or wastage
  record may be associated with at most one inventory movement. Opening
  balances and manual adjustments do not have one of those source records.
- `daily_stock` is a daily snapshot, not another transaction header. The
  `business_calendar` and `daily_product_sales` tables are supporting
  historical/analytical data; they are not required to post a sale.
- No natural one-to-one relationship between core business entities is
  present in the datasets. The optional one-to-zero-or-one movement link is a
  posting relationship, not a claim that the source files already contain
  those movements.

The diagram omits `source_import_batch_id` provenance links on some category,
product, supplier, and purchase-child records for readability. The proposed
foreign keys and import treatment for each table are specified in
[`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md).
