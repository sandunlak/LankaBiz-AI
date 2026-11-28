#!/usr/bin/env python3
"""Sanity checks for the synthetic dataset. Run: python3 validate_dataset.py --data ../../data"""
import argparse
import os

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="../../data")
    a = ap.parse_args()
    raw = os.path.join(a.data, "raw", "original_shop_files")
    gt = os.path.join(a.data, "documentation", "synthetic_ground_truth")
    stock = pd.read_csv(os.path.join(raw, "stock_original.csv"), parse_dates=["date"])
    prod = pd.read_csv(os.path.join(raw, "products_original.csv"))
    truth = pd.read_csv(os.path.join(gt, "true_demand_daily.csv"), parse_dates=["date"])

    # 1. stock identity
    calc = (stock.opening_stock + stock.received_qty + stock.returned_to_stock_qty
            - stock.sold_qty - stock.wastage_qty + stock.adjustment_qty)
    bad = (calc - stock.closing_stock).abs() > 1e-6
    print(f"[1] stock identity violations: {int(bad.sum())} of {len(stock)}")
    # 2. continuity
    stock = stock.sort_values(["sku", "date"])
    prev = stock.groupby("sku")["closing_stock"].shift(1)
    cont = ((stock.opening_stock - prev).abs() > 1e-6) & prev.notna()
    print(f"[2] opening != previous closing: {int(cont.sum())}")
    print(f"[3] negative closing stock rows: {int((stock.closing_stock < -1e-9).sum())}")

    # 4. stockouts and wastage by category
    t = truth[truth.shop_closed == 0].merge(prod[["sku", "category"]], on="sku")
    so = t.groupby("category")["stockout_flag"].mean().mul(100).round(1)
    lost = (t.groupby("category")["lost_qty"].sum() / t.groupby("category")["true_demand_qty"].sum() * 100).round(2)
    s2 = stock.merge(prod[["sku", "category"]], on="sku")
    wr = (s2.groupby("category")["wastage_qty"].sum() / s2.groupby("category")["sold_qty"].sum() * 100).round(2)
    print("\n[4] by category: stockout days %, lost demand %, wastage as % of units sold")
    print(pd.DataFrame({"stockout_days_%": so, "lost_demand_%": lost, "wastage_%": wr}))

    # 5. forecasting signal: moving average vs same-weekday-last-week vs gradient boosting
    cutoff = truth.date.max() - pd.Timedelta(days=56)
    top = (truth.groupby("sku")["sold_qty"].sum().sort_values(ascending=False).head(25).index)
    df = truth[truth.sku.isin(top) & (truth.shop_closed == 0)].sort_values(["sku", "date"]).copy()
    g = df.groupby("sku")["sold_qty"]
    df["lag1"], df["lag7"], df["lag14"] = g.shift(1), g.shift(7), g.shift(14)
    df["ma7"] = g.transform(lambda x: x.shift(1).rolling(7).mean())
    df["dow"], df["month"], df["dom"] = df.date.dt.dayofweek, df.date.dt.month, df.date.dt.day
    df = df.dropna()
    test = df[df.date > cutoff]
    train = df[df.date <= cutoff]

    def wape(y, yh):
        return float(np.abs(y - yh).sum() / y.sum() * 100)
    print("\n[5] 8-week chronological test, top-25 products by volume (WAPE %, lower is better)")
    print(f"    7-day moving average     : {wape(test.sold_qty, test.ma7):.1f}")
    print(f"    same weekday last week   : {wape(test.sold_qty, test.lag7):.1f}")
    try:
        from sklearn.ensemble import HistGradientBoostingRegressor
        feats = ["lag1", "lag7", "lag14", "ma7", "dow", "month", "dom", "unit_price", "promo_discount_pct"]
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06, random_state=0)
        m.fit(train[feats], train.sold_qty)
        print(f"    gradient boosting        : {wape(test.sold_qty, m.predict(test[feats])):.1f}")
    except ImportError:
        print("    (scikit-learn not installed - skipped)")


if __name__ == "__main__":
    main()
