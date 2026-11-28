# Data dictionary — processed files

All files: CSV, UTF-8, dates `YYYY-MM-DD`, times `HH:MM` (24-hour), money in LKR as numbers, blank = unknown (never invented). Quantity for `kg` products can be fractional (0.25 steps); other units are whole numbers.
**Synthetic data** — see `data_source.md`.

## Required files (as in your specification)

### products.csv (147 rows)
| Column | Meaning |
|---|---|
| product_id | unique ID, category code + number (e.g. `RICE001`, `DAIR004`) |
| product_name | name as sold |
| category | one of 12 categories |
| unit | `kg` (loose, sold by weight), `packet`, or `each` |
| cost_price_lkr, selling_price_lkr | latest prices at end of period; history is in `price_history.csv` |
| reorder_level | **derived** = average daily sales x (supplier lead time + 2 days), rounded up. A real owner should confirm it |

### sales.csv (~153k rows; one row per product per invoice)
| Column | Meaning |
|---|---|
| sale_date | date of sale |
| invoice_id | invoice (`INV000001`); each product appears at most once per invoice |
| product_id | foreign key to products |
| quantity | units sold, greater than 0 |
| unit_price_lkr | price per unit before discount |
| discount_lkr | discount amount for the line |
| line_total_lkr | `quantity x unit_price_lkr - discount_lkr` |
| sale_time | `HH:MM` (extra column added after the spec columns, useful for peak-hour analysis) |

### purchases.csv (~10.7k rows)
`purchase_date` (the date goods were received), `supplier_id`, `purchase_invoice` (one per supplier order, `PINV000001`), `product_id`, `quantity` (quantity actually received), `unit_cost_lkr`. Orders not yet received are excluded.

### suppliers.csv (10 rows)
`supplier_id` (`SUP001`...), `supplier_name` (fictional), `usual_lead_time_days`.

### daily_stock.csv (53,655 rows = 147 products x 365 days)
| Column | Meaning |
|---|---|
| stock_date, product_id | one row per product per day |
| opening_qty, received_qty, sold_qty, wastage_qty, closing_qty | as in your spec |
| returned_qty, adjustment_qty | extra columns: units returned to shelf, and stock-count corrections (+/-) |

Identity on every row: `closing_qty = opening_qty + received_qty + returned_qty - sold_qty - wastage_qty + adjustment_qty`. Opening stock equals the previous day's closing stock. `sold_qty` here comes from the stock book, so it is complete even on the two days missing from the POS export.

### wastage.csv (~1.5k rows)
`wastage_date`, `product_id`, `quantity`, `reason` (Expired, Damaged, Spillage, Refrigeration failure, Unexplained loss).

### daily_product_sales.csv (53,655 rows; ML-ready)
| Column | Meaning |
|---|---|
| date, product_id | one row per product per day, including days with no sales |
| units_sold | units sold that day; **0 is a real zero**. Blank on the two days missing from the POS export (unknown, not zero) |
| stockout_flag | 1 if closing stock was zero on an open day. Sales on a flagged day may understate demand |
| shop_open | 0 on the New Year closure days (2026-04-13, 2026-04-14), otherwise 1 |

## Optional extra files
| File | Contents |
|---|---|
| returns.csv | `return_date, invoice_id, product_id, quantity, refund_lkr, reason, restocked`. Sales quantities are gross; net sales = sales - returns |
| calendar.csv | one row per day: day of week, weekend, Poya, public holiday name, shop closed. Dates are approximate |
| price_history.csv | `product_id, effective_date, selling_price_lkr, cost_price_lkr` for every price change (vegetables change weekly) |

## Other documentation
- `data_source.md` — where the data comes from, and what to fill in for real data.
- `data_quality_report.md` — what was wrong with the raw export and how it was fixed, with counts.
- `cleaning_log.csv` — every individual cleaning action.
- `synthetic_ground_truth/` — answer keys (true demand, injected defects, planted anomalies, promotions). Use to check your own work, never as model input.

## Importing into PostgreSQL
Load sales, purchases and stock as **historical** records through an import job, not through the POS sale endpoint, so they do not deduct stock or trigger notifications again. Make the import idempotent: unique keys `(invoice_id, product_id)` for sales, `(purchase_invoice, product_id)` for purchases, `(stock_date, product_id)` for daily stock, and use `INSERT ... ON CONFLICT DO NOTHING`.
