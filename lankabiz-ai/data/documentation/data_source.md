# Data source

## Summary
**This dataset is synthetic.** It is not from a real shop. No owner, customer or business supplied it, so there is no consent letter, and nothing here may be described as real shop data.

| Item | Value |
|---|---|
| Origin | Simulated by `ml/synthetic_data/generate_shop_data.py` |
| Seed | 42 (re-running gives identical files) |
| Simulated shop | A small Sri Lankan grocery / mini supermarket, 147 products in 12 categories, 10 fictional suppliers |
| Period | 2025-11-28 to 2026-11-27 (365 days; closed 2026-04-13 and 2026-04-14) |
| Currency | LKR. Prices are plausible levels chosen by the author, **not** official or observed prices |
| Customer data | None exists |
| Raw files | `data/raw/original_shop_files/` (deliberately dirty, as a POS or notebook export would be) |
| Processed files | `data/processed/` (made by `ml/data_pipeline/clean_and_build.py`) |
| Answer keys | `data/documentation/synthetic_ground_truth/` (not available for real data; do not use as model features) |

## How the simulator works
Each day: demand per product (weekday, salary week, Sinhala and Tamil New Year, Christmas, Thai Pongal, Eid, Deepavali, Vesak, Poya days, hot season, monsoon, promotions, slow growth, random noise) -> sales limited by available stock (so stockouts hide demand) -> invoices with several lines -> owner reorders using a 14-day moving average -> supplier deliveries with occasional delays and short deliveries -> FIFO expiry of perishables, damage, returns and stock-count adjustments.

Then realistic defects were injected into the sales export (duplicates, naming variants, missing SKU or price, bad quantities, mixed date formats, two missing days) and five business events were planted for anomaly detection practice.

## How to describe it in your report
> Development and evaluation used a synthetic dataset produced by a documented simulator, because permission-based data from a real shop was not available within the project timeline. Results demonstrate that the pipeline works; they do not measure accuracy on real customer demand.

## If you later get real shop data
Fill in this section and keep the real files unchanged in `data/raw/original_shop_files/`:
- Shop type and general location (the shop name can be anonymised):
- Owner permission: date, who signed, where the signed letter is stored:
- Collection period:
- Original file names and formats:
- Fields the owner declined to share:
- Anonymisation applied:
- Transformations applied (the cleaning script writes `cleaning_log.csv`):
Then adapt the column mapping in `clean_and_build.py` and re-run it.

## Limitations
- Patterns in the data are ones the simulator put there; a model that finds them proves little about reality.
- Holiday and Poya dates are approximate.
- Real data will be messier (mixed units, unrecorded stockouts, missing stock books) than anything simulated here.
