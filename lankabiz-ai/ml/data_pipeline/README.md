# Data pipeline
```bash
# 1. (synthetic only) generate the raw export into data/raw/original_shop_files/
python3 ml/synthetic_data/generate_shop_data.py --out data --seed 42
# 2. clean it and build data/processed/*.csv + data/documentation/data_quality_report.md
python3 ml/data_pipeline/clean_and_build.py --data data
# 3. optional integrity + baseline-forecast check
python3 ml/synthetic_data/validate_dataset.py --data data
```
With a real shop, skip step 1, place the unchanged originals in `data/raw/original_shop_files/`, and adapt the column mapping in step 2.
