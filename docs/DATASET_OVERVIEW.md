# Retail Dataset Overview

## Scope and method

The requested filenames were **not** found in
`lankabiz-ai/data/raw/`. The project has those ten exact filenames in
`lankabiz-ai/data/processed/`, and this report profiles those files. The raw
folder instead contains these nine differently named files under
`lankabiz-ai/data/raw/original_shop_files/`:

- `calendar_holidays.csv`
- `price_history_original.csv`
- `products_original.csv`
- `purchases_original.csv`
- `returns_original.csv`
- `sales_original.csv`
- `stock_original.csv`
- `suppliers_original.csv`
- `wastage_original.csv`

There is no `daily_product_sales.csv` in the raw folder. Since the raw files
have different names and may have different contents, this report must not be
read as a direct audit of all original raw files. Their relationship to the
processed files has not been independently verified here.

The CSVs were read without editing them. Row totals exclude the header. The
five samples shown for each file are its first five data records, in file
order. Missing values count empty cells and common textual missing markers
(`NA`, `N/A`, `null`, `none`, `nan`). Duplicate records mean exact repeated
rows across every column in the same file; this does not detect similar but
non-identical records. Data types below are inferred from the values as
written: CSV itself does not store column types. Identifiers are treated as
text, and `0`/`1` fields as integers.

## Findings at a glance

| File in `lankabiz-ai/data/processed/` | Data rows | Missing cells | Exact duplicate rows after first occurrence | Date column and observed range |
|---|---:|---|---:|---|
| `calendar.csv` | 365 | `holiday_name`: 341 | 0 | `date`: 2025-11-28 to 2026-11-27 |
| `daily_product_sales.csv` | 53,655 | `units_sold`: 294 | 0 | `date`: 2025-11-28 to 2026-11-27 |
| `daily_stock.csv` | 53,655 | None found | 0 | `stock_date`: 2025-11-28 to 2026-11-27 |
| `price_history.csv` | 1,748 | None found | 0 | `effective_date`: 2025-11-28 to 2026-11-27 |
| `products.csv` | 147 | None found | 0 | No date column found |
| `purchases.csv` | 10,665 | None found | 0 | `purchase_date`: 2025-11-30 to 2026-11-27 |
| `returns.csv` | 621 | None found | 0 | `return_date`: 2025-11-30 to 2026-11-27 |
| `sales.csv` | 153,113 | None found | 0 | `sale_date`: 2025-11-28 to 2026-11-27 |
| `suppliers.csv` | 10 | None found | 0 | No date column found |
| `wastage.csv` | 1,460 | None found | 1 | `wastage_date`: 2025-11-28 to 2026-11-27 |
| **Total records across these files** | **275,439** |  | **1** |  |

The 294 missing `units_sold` cells occur on two dates in `daily_product_sales.csv`:
2026-03-09 and 2026-07-22, with 147 missing cells on each date. They are blanks,
not observed zero sales, so they should not be treated as zero without
additional evidence. The single repeated exact row in `wastage.csv` is
`2026-01-29, BAKE005, 3.0, Expired` (it appears twice).

## Per-file details and sample records

### `calendar.csv`

**What it appears to contain:** One row per date, with day-of-week and
calendar/closure indicators. The date span is 2025-11-28 through 2026-11-27.
There are 365 rows.

**Possible grocery-system use:** Calendar context for opening-day schedules,
holiday planning, and interpreting daily sales. The file alone does not
establish that these dates or holiday labels are authoritative for a
particular shop.

| Column | Inferred type | Missing |
|---|---|---:|
| `date` | Date (`YYYY-MM-DD`) | 0 |
| `day_of_week` | Text | 0 |
| `is_weekend` | Integer (0/1 values) | 0 |
| `is_poya` | Integer (0/1 values) | 0 |
| `is_public_holiday` | Integer (0/1 values) | 0 |
| `holiday_name` | Text | 341 |
| `is_shop_closed` | Integer (0/1 values) | 0 |

| date | day_of_week | is_weekend | is_poya | is_public_holiday | holiday_name | is_shop_closed |
|---|---|---:|---:|---:|---|---:|
| 2025-11-28 | Friday | 0 | 0 | 0 | *(blank)* | 0 |
| 2025-11-29 | Saturday | 1 | 0 | 0 | *(blank)* | 0 |
| 2025-11-30 | Sunday | 1 | 0 | 0 | *(blank)* | 0 |
| 2025-12-01 | Monday | 0 | 0 | 0 | *(blank)* | 0 |
| 2025-12-02 | Tuesday | 0 | 0 | 0 | *(blank)* | 0 |

### `daily_product_sales.csv`

**What it appears to contain:** Daily per-product sales quantities with
stockout and shop-open indicators. The date span is 2025-11-28 through
2026-11-27. There are 53,655 rows.

**Possible grocery-system use:** Daily demand summaries, forecasting, and
stockout-aware replenishment analysis. Missing `units_sold` values on
2026-03-09 and 2026-07-22 must remain unknown until clarified; treating them as
zero would assert sales were observed to be zero.

| Column | Inferred type | Missing |
|---|---|---:|
| `date` | Date (`YYYY-MM-DD`) | 0 |
| `product_id` | Text identifier | 0 |
| `units_sold` | Number (integer or decimal values) | 294 |
| `stockout_flag` | Integer | 0 |
| `shop_open` | Integer | 0 |

| date | product_id | units_sold | stockout_flag | shop_open |
|---|---|---:|---:|---:|
| 2025-11-28 | BAKE001 | 41.0 | 0 | 1 |
| 2025-11-28 | BAKE002 | 10.0 | 0 | 1 |
| 2025-11-28 | BAKE003 | 1.0 | 0 | 1 |
| 2025-11-28 | BAKE004 | 17.0 | 0 | 1 |
| 2025-11-28 | BAKE005 | 1.0 | 0 | 1 |

### `daily_stock.csv`

**What it appears to contain:** A daily stock movement/balance record for each
product, including opening, received, sold, wasted, returned, adjusted, and
closing quantities. The date span is 2025-11-28 through 2026-11-27. There are
53,655 rows.

**Possible grocery-system use:** Inventory history, stock reconciliation, and
comparison of stock movements against sales, purchases, returns, and wastage.
The profile does not validate that the arithmetic or the recorded quantities
are correct.

| Column | Inferred type | Missing |
|---|---|---:|
| `stock_date` | Date (`YYYY-MM-DD`) | 0 |
| `product_id` | Text identifier | 0 |
| `opening_qty` | Number | 0 |
| `received_qty` | Number | 0 |
| `sold_qty` | Number | 0 |
| `wastage_qty` | Number | 0 |
| `closing_qty` | Number | 0 |
| `returned_qty` | Number | 0 |
| `adjustment_qty` | Number | 0 |

| stock_date | product_id | opening_qty | received_qty | sold_qty | wastage_qty | closing_qty | returned_qty | adjustment_qty |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-11-28 | BAKE001 | 180.0 | 0.0 | 41.0 | 0.0 | 139.0 | 0.0 | 0.0 |
| 2025-11-28 | BAKE002 | 138.0 | 0.0 | 10.0 | 0.0 | 128.0 | 0.0 | 0.0 |
| 2025-11-28 | BAKE003 | 56.0 | 0.0 | 1.0 | 0.0 | 55.0 | 0.0 | 0.0 |
| 2025-11-28 | BAKE004 | 90.0 | 0.0 | 17.0 | 0.0 | 73.0 | 0.0 | 0.0 |
| 2025-11-28 | BAKE005 | 36.0 | 0.0 | 1.0 | 0.0 | 35.0 | 0.0 | 0.0 |

### `price_history.csv`

**What it appears to contain:** Product price values effective from particular
dates. The date span is 2025-11-28 through 2026-11-27. There are 1,748 rows.

**Possible grocery-system use:** Historical price lookup, margin analysis,
price-change auditing, and matching a sale to the price effective at that time.
The file does not establish whether the recorded prices were actually charged.

| Column | Inferred type | Missing |
|---|---|---:|
| `product_id` | Text identifier | 0 |
| `effective_date` | Date (`YYYY-MM-DD`) | 0 |
| `selling_price_lkr` | Number | 0 |
| `cost_price_lkr` | Number | 0 |

| product_id | effective_date | selling_price_lkr | cost_price_lkr |
|---|---|---:|---:|
| RICE001 | 2025-11-28 | 230.0 | 205.0 |
| RICE001 | 2026-09-20 | 235.0 | 205.0 |
| RICE001 | 2026-09-27 | 235.0 | 210.0 |
| RICE002 | 2025-11-28 | 255.0 | 225.0 |
| RICE002 | 2026-05-09 | 270.0 | 225.0 |

### `products.csv`

**What it appears to contain:** Product descriptions, category/unit labels,
current-looking cost and selling prices, and a reorder threshold. There are
147 rows and no date column.

**Possible grocery-system use:** Product catalogue and unit/category
information for sales, purchasing, inventory, and reporting. The observed
prices and reorder levels should not be considered approved business rules
without confirmation.

| Column | Inferred type | Missing |
|---|---|---:|
| `product_id` | Text identifier | 0 |
| `product_name` | Text | 0 |
| `category` | Text | 0 |
| `unit` | Text | 0 |
| `cost_price_lkr` | Number | 0 |
| `selling_price_lkr` | Number | 0 |
| `reorder_level` | Integer | 0 |

| product_id | product_name | category | unit | cost_price_lkr | selling_price_lkr | reorder_level |
|---|---|---|---|---:|---:|---:|
| RICE001 | Nadu Rice (loose) | Rice & Grains | kg | 210.0 | 235.0 | 124 |
| RICE002 | Samba Rice (loose) | Rice & Grains | kg | 250.0 | 285.0 | 102 |
| RICE003 | Keeri Samba Rice (loose) | Rice & Grains | kg | 285.0 | 320.0 | 71 |
| RICE004 | Red Raw Rice (loose) | Rice & Grains | kg | 220.0 | 250.0 | 38 |
| RICE005 | Basmati Rice 1kg | Rice & Grains | packet | 570.0 | 645.0 | 9 |

### `purchases.csv`

**What it appears to contain:** Product quantities and unit costs associated
with supplier IDs, purchase invoice IDs, and purchase dates. The date span is
2025-11-30 through 2026-11-27. There are 10,665 rows.

**Possible grocery-system use:** Recording received stock, supplier purchase
history, and purchase-cost analysis. The rows alone do not say whether every
purchase is a complete order or whether a date means order, dispatch, or
receipt.

| Column | Inferred type | Missing |
|---|---|---:|
| `purchase_date` | Date (`YYYY-MM-DD`) | 0 |
| `supplier_id` | Text identifier | 0 |
| `purchase_invoice` | Text identifier | 0 |
| `product_id` | Text identifier | 0 |
| `quantity` | Number | 0 |
| `unit_cost_lkr` | Number | 0 |

| purchase_date | supplier_id | purchase_invoice | product_id | quantity | unit_cost_lkr |
|---|---|---|---|---:|---:|
| 2025-11-30 | SUP001 | PINV000001 | PULS003 | 20.0 | 520.49 |
| 2025-11-30 | SUP007 | PINV000008 | VEGE017 | 5.0 | 181.33 |
| 2025-12-01 | SUP003 | PINV000002 | SPIC002 | 24.0 | 450.07 |
| 2025-12-01 | SUP004 | PINV000003 | CANN014 | 12.0 | 888.57 |
| 2025-12-01 | SUP001 | PINV000004 | RICE008 | 12.0 | 517.99 |

### `returns.csv`

**What it appears to contain:** Product returns linked to invoice IDs, with a
date, quantity, refund, reason, and restocked indicator. The date span is
2025-11-30 through 2026-11-27. There are 621 rows.

**Possible grocery-system use:** Return/refund history and, after verification
of `restocked`, possible inventory adjustments and return-reason reporting.
The profile does not confirm that an invoice ID exists in `sales.csv` or that
the refund amount is correct.

| Column | Inferred type | Missing |
|---|---|---:|
| `return_date` | Date (`YYYY-MM-DD`) | 0 |
| `invoice_id` | Text identifier | 0 |
| `product_id` | Text identifier | 0 |
| `quantity` | Number | 0 |
| `refund_lkr` | Number | 0 |
| `reason` | Text | 0 |
| `restocked` | Integer | 0 |

| return_date | invoice_id | product_id | quantity | refund_lkr | reason | restocked |
|---|---|---|---:|---:|---|---:|
| 2025-12-01 | INV000041 | SUGR001 | 1.75 | 542.5 | Damaged | 0 |
| 2025-11-30 | INV000076 | BEVR005 | 2.0 | 840.0 | Damaged | 0 |
| 2025-12-01 | INV000129 | SPIC018 | 1.0 | 180.0 | Expired | 0 |
| 2025-12-01 | INV000235 | SUGR001 | 4.25 | 1317.5 | Expired | 0 |
| 2025-12-02 | INV000438 | SNCK001 | 1.0 | 220.0 | Damaged | 0 |

### `sales.csv`

**What it appears to contain:** Product-level sale lines, with invoice IDs,
date/time, quantity, unit price, discount, and line total. The date span is
2025-11-28 through 2026-11-27. There are 153,113 rows.

**Possible grocery-system use:** Sales history, receipts, revenue summaries,
and product demand analysis. Arithmetic, invoice grouping, and whether values
represent actual transactions have not been independently validated.

| Column | Inferred type | Missing |
|---|---|---:|
| `sale_date` | Date (`YYYY-MM-DD`) | 0 |
| `invoice_id` | Text identifier | 0 |
| `product_id` | Text identifier | 0 |
| `quantity` | Number | 0 |
| `unit_price_lkr` | Number | 0 |
| `discount_lkr` | Number | 0 |
| `line_total_lkr` | Number | 0 |
| `sale_time` | Time (`HH:MM`) | 0 |

| sale_date | invoice_id | product_id | quantity | unit_price_lkr | discount_lkr | line_total_lkr | sale_time |
|---|---|---|---:|---:|---:|---:|---|
| 2025-11-28 | INV000001 | BAKE001 | 1.0 | 160.0 | 0.0 | 160.0 | 06:59 |
| 2025-11-28 | INV000001 | HOME007 | 2.0 | 16.0 | 0.0 | 32.0 | 06:59 |
| 2025-11-28 | INV000001 | SPIC001 | 1.0 | 960.0 | 0.0 | 960.0 | 06:59 |
| 2025-11-28 | INV000001 | VEGE003 | 2.0 | 340.0 | 0.0 | 680.0 | 06:59 |
| 2025-11-28 | INV000002 | RICE001 | 1.5 | 230.0 | 0.0 | 345.0 | 06:59 |

### `suppliers.csv`

**What it appears to contain:** Supplier IDs and names plus a usual lead-time
value in days. There are 10 rows and no date column.

**Possible grocery-system use:** Supplier reference information and a
lead-time input to purchase planning. The file does not verify supplier
identity, contact details, contracts, or actual delivery performance.

| Column | Inferred type | Missing |
|---|---|---:|
| `supplier_id` | Text identifier | 0 |
| `supplier_name` | Text | 0 |
| `usual_lead_time_days` | Integer | 0 |

| supplier_id | supplier_name | usual_lead_time_days |
|---|---|---:|
| SUP001 | Pettah Grain Traders | 2 |
| SUP002 | Lanka Dairy Distributors | 2 |
| SUP003 | Island Spice & Oil Company | 3 |
| SUP004 | Colombo FMCG Wholesale | 3 |
| SUP005 | Ceylon Biscuit & Snack Agency | 2 |

### `wastage.csv`

**What it appears to contain:** Dated product quantities marked as wasted,
with a reason. The date span is 2025-11-28 through 2026-11-27. There are
1,460 rows, including one exact duplicate pair.

**Possible grocery-system use:** Wastage recording, loss reporting, and
inventory reconciliation. The repeated row should be checked against its
source before deciding whether it is a duplicate event or two identical
events.

| Column | Inferred type | Missing |
|---|---|---:|
| `wastage_date` | Date (`YYYY-MM-DD`) | 0 |
| `product_id` | Text identifier | 0 |
| `quantity` | Number | 0 |
| `reason` | Text | 0 |

| wastage_date | product_id | quantity | reason |
|---|---|---:|---|
| 2025-11-28 | RICE008 | 1.0 | Damaged |
| 2025-11-29 | PULS003 | 0.25 | Spillage |
| 2025-11-30 | SPIC007 | 2.0 | Damaged |
| 2025-11-30 | BAKE002 | 109.0 | Expired |
| 2025-11-30 | BAKE003 | 45.0 | Expired |

## What this profile does not establish

- The actual owner, source system, store, location, or real-world provenance
  of these records.
- That the files all describe one real grocery shop or even share the same
  source. Repeated-looking product and supplier identifiers are not proof.
- Whether values, dates, prices, units, holiday information, or business
  events are accurate or approved for operational use.
- Whether IDs link correctly between files, whether amounts balance, or
  whether stock arithmetic is valid. Those require separate validation.
- The meaning of empty `holiday_name` values (for example, “not a holiday”
  versus “not supplied”).
- Whether the exact repeated wastage row represents a data-entry duplicate
  or two legitimate identical events.
- The intended treatment or origin of the blank `units_sold` observations.

This is a descriptive profile only. It does not create database tables or
recommend a final database design.

## Teaching notes

1. **Dataset:** A collection of related information organized so it can be
   examined or used together. For example, `sales.csv` is a dataset of sale
   lines; it has 153,113 data records.
2. **CSV file:** A plain-text file where each line is usually a record and
   commas separate the values. For example, `products.csv` is a CSV file with
   a header line naming fields such as `product_id` and `product_name`.
3. **Record and column:** A record is one row of values; a column is one
   named kind of value repeated across records. In `sales.csv`, the sample
   `2025-11-28, INV000001, BAKE001, 1.0, 160.0, 0.0, 160.0, 06:59` is one
   record. `sale_date` is a column.
4. **Missing values:** A field has no recorded value. In `calendar.csv`,
   `holiday_name` is blank in 341 records. In `daily_product_sales.csv`,
   `units_sold` is blank for every product on two dates. A missing value is
   not automatically zero: the sales quantity may be unknown rather than
   known to be zero.
5. **Duplicate records:** Two or more rows repeat the same values. In
   `wastage.csv`, the row `2026-01-29, BAKE005, 3.0, Expired` appears twice.
   The repetition deserves investigation; identical-looking rows do not by
   themselves prove whether an event happened twice.
6. **Why investigate before database design?** The files reveal what fields
   actually exist, their observed formats, missingness, and repetition. For
   example, `sales.csv` has a `sale_time` column as well as `sale_date`, while
   `daily_product_sales.csv` has blanks that must not silently become zero.
   Understanding those facts first helps avoid losing information, choosing
   unsuitable field types, or encoding unverified business assumptions into
   tables.

## Human evaluation checklist

- [ ] Confirm that the intended files to analyze are the processed files
      under `lankabiz-ai/data/processed/`, or provide the expected raw files
      under `lankabiz-ai/data/raw/`.
- [ ] Confirm whether the raw originals, processed files, or both should be
      treated as the authoritative source for the next phase.
- [ ] Ask the data owner what the 341 blank calendar `holiday_name` values
      mean.
- [ ] Ask the data owner about the missing `units_sold` values on
      2026-03-09 and 2026-07-22; do not convert them to zero without approval.
- [ ] Review the repeated wastage row and decide whether it represents one
      duplicate or two real events.
- [ ] Confirm whether these files belong to one store and whether their
      records are real, synthetic, sample, or mixed data.
- [ ] Confirm identifier relationships, units, currency, and business
      meanings with a knowledgeable owner before relying on them.
- [ ] Approve these findings before proceeding to database design or another
      project phase.
