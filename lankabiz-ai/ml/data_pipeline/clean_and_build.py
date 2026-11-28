#!/usr/bin/env python3
"""
LankaBiz AI - clean the raw shop export and build the final processed CSV package.

Reads  data/raw/original_shop_files/*.csv   (never modified)
Writes data/processed/*.csv                  (import-ready)
       data/documentation/data_quality_report.md and cleaning_log.csv

Cleaning principles
  * Never invent data. A fix is only applied when a second source (the stock ledger,
    the price history, the product master) independently confirms it.
  * Anything that cannot be confirmed is removed from the model data and listed in the log.
  * Missing days stay missing (blank), they are not turned into zero demand.

Run: python3 clean_and_build.py --data ../../data
"""
import argparse
import math
import os
import re

import numpy as np
import pandas as pd

CAT_CODE = {"Rice & Grains": "RICE", "Pulses": "PULS", "Flour & Baking": "FLOU", "Sugar & Salt": "SUGR",
            "Tea & Beverages": "BEVR", "Dairy & Eggs": "DAIR", "Oils & Spices": "SPIC",
            "Canned & Packaged": "CANN", "Biscuits & Snacks": "SNCK", "Bakery": "BAKE",
            "Vegetables & Fruits": "VEGE", "Household & Personal Care": "HOME"}
UNIT_MAP = {"pack": "packet", "each": "each", "kg": "kg"}
REASON_MAP = {"expired": "Expired", "damaged": "Damaged", "spillage": "Spillage",
              "refrigeration_failure": "Refrigeration failure", "unexplained_loss": "Unexplained loss"}
TOL = 1e-6


def norm(s):
    s = str(s).lower().replace("loose", "")
    return re.sub(r"[^a-z0-9]", "", s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="../../data")
    a = ap.parse_args()
    raw = os.path.join(a.data, "raw", "original_shop_files")
    out = os.path.join(a.data, "processed")
    doc = os.path.join(a.data, "documentation")
    os.makedirs(out, exist_ok=True)
    os.makedirs(doc, exist_ok=True)
    log = []  # (sale_line_id, step, action, detail)
    stats = {}

    # ---------------- master data -------------------------------------
    prod = pd.read_csv(os.path.join(raw, "products_original.csv"))
    sup = pd.read_csv(os.path.join(raw, "suppliers_original.csv"))
    sku2pid, cnt = {}, {}
    for r in prod.itertuples():
        n = int(r.sku.split("-")[1])
        sku2pid[r.sku] = f"{CAT_CODE[r.category]}{n:03d}"
    sup2id = {s: f"SUP{int(s[1:]):03d}" for s in sup.supplier_id}
    name_key = {norm(n): s for s, n in zip(prod.sku, prod.product_name)}
    assert len(name_key) == len(prod), "product names are not unique after normalisation"
    price_hist = pd.read_csv(os.path.join(raw, "price_history_original.csv"), parse_dates=["effective_date"])
    stock_raw = pd.read_csv(os.path.join(raw, "stock_original.csv"), parse_dates=["date"])

    # ---------------- sales cleaning ----------------------------------
    s = pd.read_csv(os.path.join(raw, "sales_original.csv"), dtype={"sku": str})
    stats["sales_rows_raw"] = len(s)
    # 1. dates
    dt = pd.to_datetime(s.sale_datetime, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    bad = dt.isna()
    dt[bad] = pd.to_datetime(s.sale_datetime[bad], format="%d/%m/%Y %H:%M", errors="coerce")
    stats["date_reformatted"] = int(bad.sum())
    stats["date_unparseable"] = int(dt.isna().sum())
    for i in s.index[bad]:
        log.append((s.at[i, "sale_line_id"], "date_format", "reformatted", s.at[i, "sale_datetime"]))
    s["dt"] = dt
    s = s[s.dt.notna()].copy()
    # 2. product identity
    s["name_sku"] = s.product_name.map(lambda x: name_key.get(norm(x)))
    miss = s.sku.isna()
    stats["sku_filled_from_name"] = int((miss & s.name_sku.notna()).sum())
    stats["sku_unresolvable"] = int((miss & s.name_sku.isna()).sum())
    for i in s.index[miss & s.name_sku.notna()]:
        log.append((s.at[i, "sale_line_id"], "missing_sku", "filled_from_product_name", s.at[i, "product_name"]))
    s.loc[miss, "sku"] = s.loc[miss, "name_sku"]
    stats["name_variants_matched"] = int(((s.product_name != s.sku.map(dict(zip(prod.sku, prod.product_name)))) & s.sku.notna()).sum())
    mism = s.sku.notna() & s.name_sku.notna() & (s.sku != s.name_sku)
    stats["sku_name_conflicts"] = int(mism.sum())
    s = s[s.sku.notna()].copy()
    s = s[s.sku.isin(prod.sku)].copy()
    # 3. duplicates (an invoice holds each SKU once)
    d = s.duplicated(["invoice_id", "sku"], keep="first")
    stats["duplicates_removed"] = int(d.sum())
    for i in s.index[d]:
        log.append((s.at[i, "sale_line_id"], "duplicate_line", "removed", f"{s.at[i, 'invoice_id']} {s.at[i, 'sku']}"))
    s = s[~d].copy()
    # 4. missing unit price: recover from price history, verified against line_total
    s["date"] = s.dt.dt.normalize()
    ph = price_hist.sort_values("effective_date").rename(columns={"effective_date": "date"})
    s = s.sort_values("date")
    s = pd.merge_asof(s, ph[["date", "sku", "selling_price"]].sort_values("date"), on="date", by="sku", direction="backward")
    s = s.sort_values("sale_line_id").reset_index(drop=True)
    npz = s.unit_price.isna()
    stats["unit_price_recovered"] = int(npz.sum())
    derived = s.line_total / (s.quantity * (1 - s.discount_pct / 100.0))
    agree = (derived[npz] - s.selling_price[npz]).abs() < 0.02
    stats["unit_price_recovery_confirmed_by_line_total"] = int(agree.sum())
    for i in s.index[npz]:
        log.append((s.at[i, "sale_line_id"], "missing_unit_price", "filled_from_price_history", s.at[i, "selling_price"]))
    s.loc[npz, "unit_price"] = s.loc[npz, "selling_price"]
    # price sanity: price != history price (data-entry errors)
    pe = ((s.unit_price - s.selling_price).abs() > 0.5)
    stats["price_mismatch_vs_history"] = int(pe.sum())
    s["price_flag"] = pe
    for i in s.index[pe]:
        log.append((s.at[i, "sale_line_id"], "price_mismatch", "corrected_to_price_history",
                    f"recorded {s.at[i, 'unit_price']} vs list {s.at[i, 'selling_price']}"))
    s.loc[pe, "unit_price"] = s.loc[pe, "selling_price"]
    # 5. quantity problems -> confirm against the stock ledger
    s["qty_fix"] = ""
    stock_sold = stock_raw.set_index(["date", "sku"])["sold_qty"]
    missing_days = sorted(set(pd.to_datetime(
        [d for d in pd.date_range(s.date.min(), s.date.max()) if d not in set(s.date.unique())])))
    closed = set(pd.read_csv(os.path.join(raw, "calendar_holidays.csv"), parse_dates=["date"]).query("is_shop_closed == 1").date)
    missing_days = [d for d in missing_days if d not in closed]
    stats["missing_sales_days"] = [d.strftime("%Y-%m-%d") for d in missing_days]

    def group_sums():
        v = s[s.quantity > 0]
        return v.groupby(["date", "sku"])["quantity"].sum()

    # 5a. x10 typos: day/SKU sum exceeds ledger by exactly 90% of one line
    sums = group_sums()
    over = pd.DataFrame({"sales": sums}).join(stock_sold.rename("ledger"), how="left")
    over["diff"] = over.ledger - over.sales
    n_typo = 0
    for (dte, sku), r in over[over["diff"] < -TOL].iterrows():
        idx = s.index[(s.date == dte) & (s.sku == sku) & (s.quantity > 0)]
        target = -r["diff"] / 0.9
        hit = [i for i in idx if abs(s.at[i, "quantity"] - target) < 1e-4]
        if len(hit) == 1:
            i = hit[0]
            log.append((s.at[i, "sale_line_id"], "quantity_typo_x10", "corrected_by_stock_ledger", f"{s.at[i, 'quantity']} -> {s.at[i, 'quantity'] / 10}"))
            s.at[i, "quantity"] = round(s.at[i, "quantity"] / 10, 4)
            s.at[i, "qty_fix"] = "x10"
            n_typo += 1
    stats["quantity_typos_corrected"] = n_typo
    # 5b. negative / zero quantities: restore only if the ledger confirms the amount
    sums = group_sums()
    n_neg = n_zero = 0
    bad_rows = s[s.quantity <= 0]
    for (dte, sku), grp in bad_rows.groupby(["date", "sku"]):
        led = stock_sold.get((dte, sku), np.nan)
        cur = sums.get((dte, sku), 0.0)
        diff = led - cur
        negs = grp[grp.quantity < 0]
        zeros = grp[grp.quantity == 0]
        tot_neg = -negs.quantity.sum()
        if len(zeros) <= 1 and (len(negs) + len(zeros)) >= 1 and len(zeros) + len(negs) == len(grp):
            ok_neg = len(zeros) == 0 and len(negs) >= 1 and abs(tot_neg - diff) < 1e-4
            ok_zero = len(zeros) == 1 and (diff - tot_neg) > TOL
            if ok_neg or ok_zero:
                for i in negs.index:
                    log.append((s.at[i, "sale_line_id"], "negative_quantity", "sign_restored_by_stock_ledger", f"{s.at[i, 'quantity']}"))
                    s.at[i, "quantity"] = -s.at[i, "quantity"]
                    s.at[i, "qty_fix"] = "sign"
                    n_neg += 1
                if ok_zero:
                    i = zeros.index[0]
                    z = round(diff - tot_neg, 4)
                    log.append((s.at[i, "sale_line_id"], "zero_quantity", "quantity_restored_by_stock_ledger", f"0 -> {z}"))
                    s.at[i, "quantity"] = z
                    s.at[i, "qty_fix"] = "zero"
                    n_zero += 1
    # 5c. a product-day with two defects (e.g. a x10 typo AND a negative line): solve only if the ledger gives a unique answer
    sums = group_sums()
    n_combo = 0
    for (dte, sku), grp in s[s.quantity <= 0].groupby(["date", "sku"]):
        led = stock_sold.get((dte, sku), np.nan)
        diff = led - sums.get((dte, sku), 0.0)
        negs, zeros = grp[grp.quantity < 0], grp[grp.quantity == 0]
        need = -negs.quantity.sum()
        grain = 0.25 if prod.set_index("sku").at[sku, "unit"] == "kg" else 1.0
        cands = s[(s.date == dte) & (s.sku == sku) & (s.quantity > 0) & (s.qty_fix == "")]
        hits = [i for i, q in cands.quantity.items()
                if len(zeros) == 0 and abs(diff + 0.9 * q - need) < 1e-4
                and abs((q / 10) / grain - round((q / 10) / grain)) < 1e-6]
        if len(hits) == 1:
            i = hits[0]
            log.append((s.at[i, "sale_line_id"], "quantity_typo_x10", "corrected_by_stock_ledger", f"{s.at[i, 'quantity']} -> {s.at[i, 'quantity'] / 10} (two defects same product-day)"))
            s.at[i, "quantity"] = round(s.at[i, "quantity"] / 10, 4)
            s.at[i, "qty_fix"] = "x10"
            n_typo += 1
            for j in negs.index:
                log.append((s.at[j, "sale_line_id"], "negative_quantity", "sign_restored_by_stock_ledger", f"{s.at[j, 'quantity']}"))
                s.at[j, "quantity"] = -s.at[j, "quantity"]
                s.at[j, "qty_fix"] = "sign"
                n_neg += 1
            n_combo += 1
    stats["quantity_typos_corrected"] = n_typo
    stats["two_defect_days_solved"] = n_combo
    stats["negative_qty_restored"] = n_neg
    stats["zero_qty_restored"] = n_zero
    rej = s.quantity <= 0
    stats["rows_rejected_unconfirmed_quantity"] = int(rej.sum())
    for i in s.index[rej]:
        log.append((s.at[i, "sale_line_id"], "invalid_quantity", "removed_unconfirmed", f"{s.at[i, 'quantity']}"))
    s = s[~rej].copy()
    # 6. recompute money fields
    s["discount_lkr"] = (s.quantity * s.unit_price * s.discount_pct / 100.0).round(2)
    s["line_total_calc"] = (s.quantity * s.unit_price - s.discount_lkr).round(2)
    unchanged = s.qty_fix.eq("") & ~s.price_flag
    stats["line_total_disagree_unchanged_rows"] = int(((s.line_total_calc - s.line_total).abs() > 0.011)[unchanged].sum())
    # 7. reconcile the whole file with the stock ledger
    sums = group_sums()
    rec = pd.DataFrame({"sales": sums}).join(stock_sold.rename("ledger"), how="outer").fillna(0.0)
    rec = rec[~rec.index.get_level_values(0).isin(missing_days)]
    resid = rec[(rec.sales - rec.ledger).abs() > 1e-4]
    stats["reconciled_groups"] = len(rec)
    stats["residual_groups"] = len(resid)
    resid_list = [(d_.strftime("%Y-%m-%d"), k_, round(r_.sales, 3), round(r_.ledger, 3)) for (d_, k_), r_ in resid.iterrows()]

    # ---------------- processed sales ----------------------------------
    s["product_id"] = s.sku.map(sku2pid)
    sales_out = pd.DataFrame({
        "sale_date": s.date.dt.strftime("%Y-%m-%d"), "invoice_id": s.invoice_id, "product_id": s.product_id,
        "quantity": s.quantity, "unit_price_lkr": s.unit_price, "discount_lkr": s.discount_lkr,
        "line_total_lkr": s.line_total_calc, "sale_time": s.dt.dt.strftime("%H:%M")})
    sales_out = sales_out.sort_values(["invoice_id", "product_id"]).reset_index(drop=True)
    sales_out.to_csv(os.path.join(out, "sales.csv"), index=False)

    # ---------------- other processed files -----------------------------
    sup_out = pd.DataFrame({"supplier_id": sup.supplier_id.map(sup2id), "supplier_name": sup.supplier_name,
                            "usual_lead_time_days": sup.typical_lead_time_days})
    sup_out.to_csv(os.path.join(out, "suppliers.csv"), index=False)

    st = stock_raw.copy()
    cal = pd.read_csv(os.path.join(raw, "calendar_holidays.csv"), parse_dates=["date"])
    open_days = set(cal[cal.is_shop_closed == 0].date)
    lead = dict(zip(prod.sku, prod.supplier_id.map(dict(zip(sup.supplier_id, sup.typical_lead_time_days)))))
    avg = st[st.date.isin(open_days)].groupby("sku")["sold_qty"].mean()
    reorder = {k: max(1, math.ceil(avg[k] * (lead[k] + 2))) for k in prod.sku}
    prod_out = pd.DataFrame({
        "product_id": prod.sku.map(sku2pid), "product_name": prod.product_name, "category": prod.category,
        "unit": prod.unit.map(UNIT_MAP), "cost_price_lkr": prod.cost_price, "selling_price_lkr": prod.selling_price,
        "reorder_level": prod.sku.map(reorder)})
    prod_out.to_csv(os.path.join(out, "products.csv"), index=False)

    p = pd.read_csv(os.path.join(raw, "purchases_original.csv"))
    pending = p[p.status == "pending"]
    p = p[p.status == "received"]
    pur_out = pd.DataFrame({
        "purchase_date": p.received_date, "supplier_id": p.supplier_id.map(sup2id),
        "purchase_invoice": p.purchase_id.str.replace("PO", "PINV"), "product_id": p.sku.map(sku2pid),
        "quantity": p.quantity_received, "unit_cost_lkr": p.unit_cost}).sort_values(
        ["purchase_date", "purchase_invoice", "product_id"]).reset_index(drop=True)
    pur_out.to_csv(os.path.join(out, "purchases.csv"), index=False)
    ds = pd.DataFrame({
        "stock_date": st.date.dt.strftime("%Y-%m-%d"), "product_id": st.sku.map(sku2pid),
        "opening_qty": st.opening_stock, "received_qty": st.received_qty, "sold_qty": st.sold_qty,
        "wastage_qty": st.wastage_qty, "closing_qty": st.closing_stock,
        "returned_qty": st.returned_to_stock_qty, "adjustment_qty": st.adjustment_qty})
    ds = ds.sort_values(["stock_date", "product_id"]).reset_index(drop=True)
    ds.to_csv(os.path.join(out, "daily_stock.csv"), index=False)
    w = pd.read_csv(os.path.join(raw, "wastage_original.csv"))
    w_out = pd.DataFrame({"wastage_date": w.date, "product_id": w.sku.map(sku2pid), "quantity": w.quantity,
                          "reason": w.reason.map(REASON_MAP)})
    w_out.to_csv(os.path.join(out, "wastage.csv"), index=False)

    # optional extras
    r = pd.read_csv(os.path.join(raw, "returns_original.csv"))
    pd.DataFrame({"return_date": r.return_date, "invoice_id": r.invoice_id, "product_id": r.sku.map(sku2pid),
                  "quantity": r.quantity, "refund_lkr": r.refund_amount, "reason": r.reason.str.replace("_", " ").str.capitalize(),
                  "restocked": r.restocked}).to_csv(os.path.join(out, "returns.csv"), index=False)
    cal_out = cal.copy()
    cal_out["date"] = cal_out.date.dt.strftime("%Y-%m-%d")
    cal_out.to_csv(os.path.join(out, "calendar.csv"), index=False)
    ph_out = price_hist.copy()
    pd.DataFrame({"product_id": ph_out.sku.map(sku2pid), "effective_date": ph_out.effective_date.dt.strftime("%Y-%m-%d"),
                  "selling_price_lkr": ph_out.selling_price, "cost_price_lkr": ph_out.cost_price}).to_csv(
        os.path.join(out, "price_history.csv"), index=False)

    # ---------------- daily_product_sales.csv (ML-ready) ---------------
    units = s.groupby(["date", "sku"])["quantity"].sum()
    g = st[["date", "sku", "closing_stock"]].copy()
    g["units_sold"] = [units.get((d_, k_), 0.0) for d_, k_ in zip(g.date, g.sku)]
    g["shop_open"] = (~g.date.isin(closed)).astype(int)
    led_map = stock_sold.to_dict()
    for (d_, k_) in [(pd.Timestamp(x[0]), x[1]) for x in resid_list]:
        m_ = (g.date == d_) & (g.sku == k_)
        g.loc[m_, "units_sold"] = led_map[(d_, k_)]
    g.loc[g.date.isin(missing_days), "units_sold"] = np.nan   # export missing -> unknown, NOT zero
    g["stockout_flag"] = (g.closing_stock <= TOL).astype(int)
    g.loc[g.shop_open == 0, "stockout_flag"] = 0
    dps = pd.DataFrame({"date": g.date.dt.strftime("%Y-%m-%d"), "product_id": g.sku.map(sku2pid),
                        "units_sold": g.units_sold.round(4), "stockout_flag": g.stockout_flag,
                        "shop_open": g.shop_open}).sort_values(["date", "product_id"]).reset_index(drop=True)
    dps.to_csv(os.path.join(out, "daily_product_sales.csv"), index=False)

    # ---------------- validation checks --------------------------------
    chk = {}
    pids = set(prod_out.product_id)
    chk["sales product_id all in products"] = bool(set(sales_out.product_id) <= pids)
    chk["purchases product_id all in products"] = bool(set(pur_out.product_id) <= pids)
    chk["purchases supplier_id all in suppliers"] = bool(set(pur_out.supplier_id) <= set(sup_out.supplier_id))
    chk["daily_stock/wastage product_id valid"] = bool(set(ds.product_id) <= pids and set(w_out.product_id) <= pids)
    calc = ds.opening_qty + ds.received_qty + ds.returned_qty - ds.sold_qty - ds.wastage_qty + ds.adjustment_qty
    chk["stock identity holds on every row"] = bool(((calc - ds.closing_qty).abs() < 1e-6).all())
    chk["no negative closing stock"] = bool((ds.closing_qty >= -1e-9).all())
    chk["no negative/zero sales quantity"] = bool((sales_out.quantity > 0).all())
    chk["line_total = qty*price - discount"] = bool(((sales_out.quantity * sales_out.unit_price_lkr - sales_out.discount_lkr - sales_out.line_total_lkr).abs() < 0.011).all())
    chk["no duplicate (invoice, product) lines"] = bool(not sales_out.duplicated(["invoice_id", "product_id"]).any())
    chk["selling price > cost price"] = bool((prod_out.selling_price_lkr > prod_out.cost_price_lkr).all())
    chk["dates are YYYY-MM-DD"] = bool(sales_out.sale_date.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all() and ds.stock_date.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all())
    rcv = pur_out.groupby(["purchase_date", "product_id"])["quantity"].sum()
    lcv = ds[ds.received_qty > 0].set_index(["stock_date", "product_id"])["received_qty"]
    chk["purchases received qty = stock ledger received_qty"] = bool(((rcv.reindex(lcv.index).fillna(-1) - lcv).abs() < 1e-6).all() and len(rcv) == len(lcv))
    for k, v in chk.items():
        assert v, f"validation failed: {k}"

    # synthetic-only: how good is the observable stockout proxy?
    gt_path = os.path.join(doc, "synthetic_ground_truth", "true_demand_daily.csv")
    proxy_txt = ""
    if os.path.exists(gt_path):
        t = pd.read_csv(gt_path, parse_dates=["date"])
        t = t[t.shop_closed == 0]
        m = g.merge(t[["date", "sku", "stockout_flag"]].rename(columns={"stockout_flag": "true_so"}), on=["date", "sku"])
        tp = int(((m.stockout_flag == 1) & (m.true_so == 1)).sum())
        proxy_txt = (f"The observable proxy `stockout_flag` (closing stock = 0) catches {tp} of {int(m.true_so.sum())} true lost-sales days "
                     f"({tp / max(1, m.true_so.sum()):.0%} recall) and is correct on {tp / max(1, int(m.stockout_flag.sum())):.0%} of the days it flags. "
                     "A real shop would not have this check; it is shown here because the data is synthetic.")

    # ---------------- cleaning log + quality report ----------------------
    resid_txt = '; '.join(f'{d_} {sku2pid[k_]} (sales {a_:g}, ledger {b_:g})' for d_, k_, a_, b_ in resid_list) or 'none'
    for d_, k_, a_, b_ in resid_list:
        log.append(('', 'unresolved_discrepancy', 'ledger_used_for_daily_product_sales', f'{d_} {k_} sales {a_} ledger {b_}'))
    pd.DataFrame(log, columns=["sale_line_id", "issue", "action", "detail"]).to_csv(os.path.join(doc, "cleaning_log.csv"), index=False)
    dtr = (sales_out.sale_date.min(), sales_out.sale_date.max())
    n_inv = sales_out.invoice_id.nunique()
    missing_md = ", ".join(stats["missing_sales_days"]) or "none"
    so_rate = dps[dps.shop_open == 1].stockout_flag.mean()
    ofl = [(f, len(pd.read_csv(os.path.join(out, f)))) for f in
           ["products.csv", "sales.csv", "purchases.csv", "suppliers.csv", "daily_stock.csv", "wastage.csv",
            "daily_product_sales.csv", "returns.csv", "calendar.csv", "price_history.csv"]]
    rows = "\n".join(f"| `{f}` | {n:,} |" for f, n in ofl)
    checks = "\n".join(f"| {k} | {'PASS' if v else 'FAIL'} |" for k, v in chk.items())
    report = f"""# Data quality report

Generated by `ml/data_pipeline/clean_and_build.py`. Raw files in `data/raw/original_shop_files/` were not modified.

> The dataset is **synthetic** (see `data_source.md`). The defects below were injected on purpose so the cleaning pipeline could be tested; the same pipeline is meant to be re-run on a real shop's export.

## Coverage
- Sales period: {dtr[0]} to {dtr[1]}; {n_inv:,} invoices; {len(sales_out):,} cleaned sales lines (raw export had {stats['sales_rows_raw']:,} rows).
- Shop closed 2026-04-13 and 2026-04-14 (New Year): `shop_open = 0` in `daily_product_sales.csv`.
- Whole days missing from the POS export: **{missing_md}**. The stock ledger shows trading on those days. In `daily_product_sales.csv`, `units_sold` is left **blank** for them (unknown, not zero). Exclude them from training and evaluation or impute them explicitly and say so.
- Purchase lines still pending (ordered, not received) are excluded from `purchases.csv`: {len(pending)}.

## Problems found in `sales_original.csv` and what was done
| Problem | Rows | Action |
|---|---|---|
| Dates not in YYYY-MM-DD (dd/mm/yyyy) | {stats['date_reformatted']} | reformatted; unparseable left: {stats['date_unparseable']} |
| Missing SKU | {stats['sku_filled_from_name']} | filled by matching the product name (unresolvable: {stats['sku_unresolvable']}) |
| Product name written differently (case, spaces, punctuation, "(loose)") | {stats['name_variants_matched']} | SKU used as the key; names taken from the product master. Conflicts between SKU and name: {stats['sku_name_conflicts']} |
| Duplicate lines (same invoice + product) | {stats['duplicates_removed']} | removed (first kept) |
| Missing unit price | {stats['unit_price_recovered']} | recovered from the price history; {stats['unit_price_recovery_confirmed_by_line_total']} confirmed against `line_total` |
| Unit price different from the price list on that date | {stats['price_mismatch_vs_history']} | set to the list price (logged; looks like a keying slip, e.g. 118 instead of 1180) |
| Quantity typo (x10) | {stats['quantity_typos_corrected']} | corrected only where the stock ledger confirmed the exact amount |
| Negative quantity | {stats['negative_qty_restored']} | sign restored only where the stock ledger confirmed the amount |
| Zero quantity | {stats['zero_qty_restored']} | quantity restored only where the stock ledger confirmed it |
| Quantity problems that could not be confirmed | {stats['rows_rejected_unconfirmed_quantity']} | removed from `sales.csv` and listed in `cleaning_log.csv` |
| Missing cashier / payment method | n/a | columns are not part of the processed spec; not needed for forecasting |

Every action is listed line by line in `cleaning_log.csv`.

## Reconciliation of sales against the stock ledger
After cleaning, daily units per product in `sales.csv` were compared with `sold_qty` in `daily_stock.csv` ({stats['reconciled_groups']:,} product-days with sales or ledger movement, excluding the missing days). **Product-days that still disagree: {stats['residual_groups']}.** These are cases the ledger cannot settle uniquely (for example two lines with the same quantity on one day, so it is unknown which holds a typo), so nothing was guessed; the affected lines are marked `unresolved_discrepancy` in `cleaning_log.csv`, and `daily_product_sales.csv` uses the stock-ledger quantity for those product-days. Affected: {resid_txt}.
Rows whose `line_total` disagreed with quantity x price x discount before any fix: {stats['line_total_disagree_unchanged_rows']}.

## Stockouts
- `stockout_flag = 1` when closing stock is zero on an open day; this happens on {so_rate:.1%} of open product-days. Zero sales on those days is **not** zero demand.
- {proxy_txt}

## Things you should still treat with care
- Some lines are legitimately large (e.g. a wedding order on 2026-02-14). They are real sales, not errors, and are kept. Handle them in anomaly detection or cap them for forecasting; do not delete them silently.
- `reorder_level` in `products.csv` is **derived** (average daily sales x (supplier lead time + 2 days)). A real shop owner should confirm it.
- Poya and holiday dates in `calendar.csv` are approximate.
- Because the data is simulated, accuracy measured on it says nothing about real customer demand.

## Output files
| File | Rows |
|---|---|
{rows}

## Automatic checks
| Check | Result |
|---|---|
{checks}
"""
    open(os.path.join(doc, "data_quality_report.md"), "w").write(report)
    for k, v in stats.items():
        print(f"{k}: {v}")
    print("checks:", all(chk.values()))
    for f, n in ofl:
        print(f"{f}: {n:,}")


if __name__ == "__main__":
    main()
