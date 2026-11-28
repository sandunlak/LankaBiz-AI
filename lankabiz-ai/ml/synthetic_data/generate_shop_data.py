#!/usr/bin/env python3
"""
LankaBiz AI - synthetic grocery-shop data generator.

*** ALL OUTPUT IS SYNTHETIC. It is NOT real shop data. ***
Use it to build and test the pipeline (cleaning, DB seed, forecasting, anomaly
detection, assistant). Replace it with real, permission-based data when you have it.

The simulator runs a day-by-day shop:
  demand (weekday / salary-week / holidays / New Year / promos / noise)
  -> stock-limited sales (stockouts hide demand)  -> invoices
  -> owner reorder rule (14-day moving average) -> supplier deliveries with delays
  -> FIFO batches for perishables -> expiry wastage, returns, adjustments

Usage:
  python3 generate_shop_data.py --out ../../data --seed 42
"""
import argparse
import math
import os
from collections import deque
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# Catalogue: (category, name, unit, cost, price, supplier, base_units_per_day,
#             shelf_life_days, case_size)
# Prices are plausible LKR levels, NOT official or real shop prices.
# ----------------------------------------------------------------------------
RG, PD, FB, SW = "Rice & Grains", "Pulses", "Flour & Baking", "Sugar & Salt"
TB, DE, OS, CP = "Tea & Beverages", "Dairy & Eggs", "Oils & Spices", "Canned & Packaged"
BS, BK, VF, HH = "Biscuits & Snacks", "Bakery", "Vegetables & Fruits", "Household & Personal Care"
PREFIX = {RG: "RG", PD: "PD", FB: "FB", SW: "SW", TB: "TB", DE: "DE", OS: "OS",
          CP: "CP", BS: "BS", BK: "BK", VF: "VF", HH: "HH"}

CATALOG = [
    # Rice & Grains
    (RG, "Nadu Rice (loose)", "kg", 205, 230, "S01", 38, 365, 25),
    (RG, "Samba Rice (loose)", "kg", 225, 255, "S01", 30, 365, 25),
    (RG, "Keeri Samba Rice (loose)", "kg", 285, 320, "S01", 22, 365, 25),
    (RG, "Red Raw Rice (loose)", "kg", 215, 240, "S01", 12, 365, 25),
    (RG, "Basmati Rice 1kg", "pack", 540, 610, "S01", 3, 365, 6),
    (RG, "Rice Flour 1kg", "pack", 240, 280, "S01", 6, 270, 12),
    (RG, "Kurakkan Flour 500g", "pack", 190, 230, "S01", 2, 270, 6),
    (RG, "Rolled Oats 400g", "pack", 520, 600, "S01", 2, 365, 6),
    # Pulses
    (PD, "Red Dhal (loose)", "kg", 290, 330, "S01", 20, 365, 25),
    (PD, "Green Gram (loose)", "kg", 420, 480, "S01", 6, 365, 10),
    (PD, "Chickpeas (loose)", "kg", 520, 590, "S01", 4, 365, 10),
    (PD, "Cowpea (loose)", "kg", 640, 720, "S01", 3, 365, 10),
    (PD, "Black Gram Urad (loose)", "kg", 700, 790, "S01", 2, 365, 10),
    (PD, "Soya Meat 90g", "pack", 120, 145, "S01", 8, 365, 24),
    (PD, "Dried Peas (loose)", "kg", 280, 330, "S01", 3, 365, 10),
    (PD, "Raw Peanuts (loose)", "kg", 640, 740, "S01", 3, 365, 10),
    # Flour & Baking
    (FB, "Wheat Flour 1kg", "pack", 215, 245, "S01", 14, 270, 12),
    (FB, "Baking Powder 100g", "pack", 160, 195, "S04", 2, 365, 12),
    (FB, "Dry Yeast 11g", "pack", 55, 70, "S04", 4, 365, 24),
    (FB, "Semolina 1kg", "pack", 260, 310, "S01", 3, 270, 12),
    (FB, "Corn Flour 250g", "pack", 140, 175, "S04", 3, 365, 12),
    (FB, "Vanilla Essence 28ml", "pack", 170, 210, "S04", 2, 540, 12),
    (FB, "Cocoa Powder 100g", "pack", 280, 340, "S04", 1.5, 365, 12),
    (FB, "Custard Powder 100g", "pack", 150, 190, "S04", 3, 365, 12),
    (FB, "Sultanas 100g", "pack", 210, 260, "S04", 3, 270, 12),
    # Sugar & Salt
    (SW, "White Sugar (loose)", "kg", 275, 310, "S01", 30, 720, 25),
    (SW, "Brown Sugar (loose)", "kg", 295, 340, "S01", 8, 720, 10),
    (SW, "Jaggery 500g", "pack", 380, 440, "S03", 3, 365, 12),
    (SW, "Kithul Treacle 375ml", "pack", 780, 890, "S03", 1.5, 540, 6),
    (SW, "Table Salt 1kg", "pack", 85, 105, "S04", 18, 720, 24),
    # Tea & Beverages
    (TB, "Ceylon Tea 400g", "pack", 520, 600, "S08", 9, 540, 12),
    (TB, "Ceylon Tea 100g", "pack", 175, 210, "S08", 12, 540, 24),
    (TB, "Instant Coffee 50g", "pack", 590, 690, "S08", 3, 540, 12),
    (TB, "Malt Drink Powder 400g", "pack", 880, 990, "S08", 4, 365, 12),
    (TB, "Cola 1.5L", "pack", 360, 420, "S08", 8, 180, 12),
    (TB, "Cola 500ml", "pack", 140, 170, "S08", 14, 180, 24),
    (TB, "Lemon Soda 1L", "pack", 230, 280, "S08", 4, 180, 12),
    (TB, "Orange Cordial 700ml", "pack", 540, 620, "S08", 3, 365, 12),
    (TB, "Bottled Water 1L", "pack", 90, 110, "S08", 16, 540, 12),
    (TB, "Bottled Water 500ml", "pack", 55, 70, "S08", 12, 540, 24),
    (TB, "Ginger Beer 400ml", "pack", 130, 160, "S08", 5, 180, 24),
    (TB, "Fruit Juice 1L", "pack", 420, 490, "S08", 3, 180, 12),
    # Dairy & Eggs
    (DE, "Milk Powder 400g", "pack", 1080, 1180, "S02", 12, 365, 12),
    (DE, "Milk Powder 1kg", "pack", 2650, 2850, "S02", 4, 365, 6),
    (DE, "Milk Powder 200g", "pack", 560, 620, "S02", 8, 365, 24),
    (DE, "Fresh Milk 1L", "pack", 400, 450, "S02", 7, 5, 12),
    (DE, "Yoghurt Cup 80g", "pack", 95, 120, "S02", 12, 14, 24),
    (DE, "Curd Pot 400ml", "pack", 270, 320, "S02", 5, 7, 6),
    (DE, "Cheese Slices 200g", "pack", 780, 890, "S02", 2, 90, 6),
    (DE, "Butter 200g", "pack", 1050, 1180, "S02", 2.5, 120, 6),
    (DE, "Sweetened Condensed Milk 390g", "pack", 480, 540, "S02", 4, 365, 12),
    (DE, "Eggs (each)", "each", 38, 45, "S09", 90, 21, 30),
    # Oils & Spices
    (OS, "Coconut Oil 1L", "pack", 870, 960, "S03", 7, 365, 12),
    (OS, "Coconut Oil 500ml", "pack", 450, 500, "S03", 6, 365, 12),
    (OS, "Vegetable Oil 1L", "pack", 740, 820, "S03", 4, 365, 12),
    (OS, "Chilli Powder 100g", "pack", 190, 230, "S03", 7, 365, 24),
    (OS, "Chilli Pieces 100g", "pack", 210, 250, "S03", 4, 365, 24),
    (OS, "Turmeric Powder 50g", "pack", 120, 150, "S03", 5, 365, 24),
    (OS, "Curry Powder 100g", "pack", 170, 210, "S03", 9, 365, 24),
    (OS, "Roasted Curry Powder 100g", "pack", 190, 235, "S03", 8, 365, 24),
    (OS, "Pepper Powder 50g", "pack", 260, 320, "S03", 3, 365, 24),
    (OS, "Cinnamon Sticks 50g", "pack", 220, 280, "S03", 2, 540, 12),
    (OS, "Cardamom 25g", "pack", 520, 640, "S03", 1.5, 540, 12),
    (OS, "Cloves 25g", "pack", 320, 400, "S03", 1.5, 540, 12),
    (OS, "Mustard Seeds 50g", "pack", 90, 120, "S03", 2, 540, 24),
    (OS, "Fenugreek Seeds 100g", "pack", 90, 120, "S03", 3, 540, 24),
    (OS, "Cumin Seeds 50g", "pack", 230, 290, "S03", 3, 540, 24),
    (OS, "Fennel Seeds 50g", "pack", 150, 190, "S03", 3, 540, 24),
    (OS, "Maldive Fish 100g", "pack", 560, 660, "S03", 2, 365, 12),
    (OS, "Goraka (Garcinia) 100g", "pack", 140, 180, "S03", 2, 365, 12),
    (OS, "Tamarind 100g", "pack", 130, 170, "S03", 3, 365, 24),
    # Canned & Packaged
    (CP, "Canned Mackerel 425g", "pack", 640, 720, "S04", 14, 720, 24),
    (CP, "Canned Tuna 185g", "pack", 620, 700, "S04", 3, 720, 24),
    (CP, "Dried Sprats 100g", "pack", 260, 320, "S04", 4, 365, 24),
    (CP, "Instant Noodles 70g", "pack", 95, 120, "S04", 22, 270, 30),
    (CP, "Spaghetti 400g", "pack", 380, 450, "S04", 4, 540, 12),
    (CP, "Coconut Milk Powder 50g", "pack", 85, 110, "S04", 8, 365, 24),
    (CP, "Coconut Milk Tin 400ml", "pack", 190, 230, "S04", 4, 540, 24),
    (CP, "Tomato Sauce 400g", "pack", 310, 370, "S04", 5, 540, 12),
    (CP, "Chilli Sauce 350g", "pack", 340, 400, "S04", 3, 540, 12),
    (CP, "Soya Sauce 275ml", "pack", 160, 200, "S04", 3, 540, 12),
    (CP, "Mixed Fruit Jam 450g", "pack", 480, 560, "S04", 2.5, 540, 12),
    (CP, "Peanut Butter 340g", "pack", 790, 900, "S04", 1.5, 540, 12),
    (CP, "Corn Flakes 300g", "pack", 750, 850, "S04", 2, 365, 12),
    (CP, "Chocolate Spread 350g", "pack", 890, 1020, "S04", 1, 540, 6),
    (CP, "Lime Pickle 350g", "pack", 420, 500, "S04", 1.5, 540, 12),
    (CP, "Baked Beans 400g", "pack", 490, 570, "S04", 1.5, 720, 12),
    # Biscuits & Snacks
    (BS, "Cream Crackers 190g", "pack", 190, 220, "S05", 20, 270, 24),
    (BS, "Marie Biscuits 200g", "pack", 160, 190, "S05", 12, 270, 24),
    (BS, "Chocolate Biscuit 100g", "pack", 120, 150, "S05", 15, 270, 36),
    (BS, "Jam Sandwich Biscuits 100g", "pack", 100, 125, "S05", 10, 270, 36),
    (BS, "Wafer Rolls 50g", "pack", 70, 90, "S05", 10, 270, 48),
    (BS, "Chocolate Bar 30g", "pack", 150, 190, "S05", 9, 270, 48),
    (BS, "Mixture Snack 100g", "pack", 110, 140, "S05", 11, 120, 24),
    (BS, "Potato Chips 50g", "pack", 160, 200, "S05", 12, 120, 24),
    (BS, "Fruit Toffee 100g", "pack", 90, 120, "S05", 8, 365, 24),
    (BS, "Family Biscuit Pack 400g", "pack", 330, 390, "S05", 4, 270, 12),
    (BS, "Cheese Crackers 80g", "pack", 130, 160, "S05", 5, 270, 24),
    (BS, "Roasted Peanuts 50g", "pack", 70, 90, "S05", 8, 180, 48),
    # Bakery (daily)
    (BK, "Bread Loaf 450g", "each", 140, 160, "S06", 40, 3, 5),
    (BK, "Plain Bun", "each", 30, 40, "S06", 30, 2, 6),
    (BK, "Fish Bun", "each", 55, 70, "S06", 12, 2, 4),
    (BK, "Kimbula Bun", "each", 30, 40, "S06", 20, 2, 6),
    (BK, "Seeni Sambol Bun", "each", 45, 60, "S06", 8, 2, 4),
    (BK, "Cake Slice", "each", 70, 90, "S06", 6, 4, 3),
    (BK, "Roast Paan 250g", "each", 85, 105, "S06", 12, 3, 4),
    # Vegetables & Fruits
    (VF, "Red Onion (loose)", "kg", 260, 320, "S07", 22, 14, 10),
    (VF, "Big Onion (loose)", "kg", 230, 290, "S07", 12, 14, 10),
    (VF, "Potato (loose)", "kg", 280, 340, "S07", 18, 14, 10),
    (VF, "Carrot (loose)", "kg", 380, 460, "S07", 6, 7, 5),
    (VF, "Tomato (loose)", "kg", 280, 360, "S07", 8, 5, 5),
    (VF, "Green Chilli (loose)", "kg", 450, 560, "S07", 3, 4, 2),
    (VF, "Brinjal (loose)", "kg", 340, 420, "S07", 4, 5, 5),
    (VF, "Beans (loose)", "kg", 520, 640, "S07", 3, 4, 5),
    (VF, "Pumpkin (loose)", "kg", 190, 250, "S07", 3, 10, 5),
    (VF, "Cabbage (loose)", "kg", 280, 350, "S07", 3, 6, 5),
    (VF, "Leeks (loose)", "kg", 420, 520, "S07", 2, 5, 5),
    (VF, "Garlic (loose)", "kg", 700, 860, "S07", 4, 30, 5),
    (VF, "Ginger (loose)", "kg", 800, 950, "S07", 2, 20, 2),
    (VF, "Lime (loose)", "kg", 600, 760, "S07", 1.5, 8, 2),
    (VF, "Banana Ambul (loose)", "kg", 260, 340, "S07", 6, 4, 5),
    (VF, "Banana Kolikuttu (loose)", "kg", 300, 380, "S07", 4, 4, 5),
    (VF, "Papaya (loose)", "kg", 180, 240, "S07", 2, 4, 5),
    (VF, "Pineapple", "each", 200, 260, "S07", 2, 5, 4),
    (VF, "Coconut", "each", 95, 120, "S07", 45, 14, 20),
    (VF, "Curry Leaves Bunch", "each", 20, 30, "S07", 8, 3, 20),
    (VF, "Gotukola Bunch", "each", 30, 45, "S07", 5, 2, 10),
    (VF, "Cassava (loose)", "kg", 160, 220, "S07", 3, 5, 5),
    (VF, "Okra (loose)", "kg", 400, 500, "S07", 3, 4, 5),
    # Household & Personal Care
    (HH, "Laundry Detergent 1kg", "pack", 520, 610, "S10", 4, 1000, 12),
    (HH, "Bath Soap 100g", "pack", 90, 115, "S10", 10, 1000, 36),
    (HH, "Dishwash Liquid 500ml", "pack", 240, 290, "S10", 4, 1000, 12),
    (HH, "Dishwash Bar 100g", "pack", 60, 80, "S10", 6, 1000, 48),
    (HH, "Toothpaste 120g", "pack", 330, 390, "S10", 5, 1000, 24),
    (HH, "Toothbrush", "pack", 120, 160, "S10", 3, 1000, 24),
    (HH, "Shampoo Sachet 10ml", "each", 12, 16, "S10", 25, 1000, 100),
    (HH, "Shampoo 180ml", "pack", 520, 620, "S10", 2, 1000, 12),
    (HH, "Sanitary Pads 8s", "pack", 280, 340, "S10", 3, 1000, 24),
    (HH, "Toilet Paper Roll", "each", 90, 115, "S10", 6, 1000, 24),
    (HH, "Tissue Box", "pack", 150, 190, "S10", 3, 1000, 24),
    (HH, "Matches Box", "each", 12, 18, "S10", 15, 1000, 120),
    (HH, "Mosquito Coils 10s", "pack", 160, 200, "S10", 3, 1000, 24),
    (HH, "Battery AA 2pc", "pack", 180, 240, "S10", 2, 1000, 12),
    (HH, "Garbage Bags 10s", "pack", 140, 180, "S10", 2, 1000, 24),
    (HH, "Bleach 500ml", "pack", 200, 250, "S10", 2, 1000, 12),
    (HH, "Floor Cleaner 500ml", "pack", 260, 320, "S10", 2, 1000, 12),
    (HH, "Hand Wash 250ml", "pack", 280, 340, "S10", 3, 1000, 12),
]

# supplier_id, name, supplies, nominal lead time (days), payment terms (days)
SUPPLIERS = [
    ("S01", "Pettah Grain Traders", "Rice, pulses, flour, sugar", 2, 7),
    ("S02", "Lanka Dairy Distributors", "Milk powder, fresh dairy, cheese, butter", 2, 7),
    ("S03", "Island Spice & Oil Company", "Oils, spices, jaggery, treacle", 3, 14),
    ("S04", "Colombo FMCG Wholesale", "Canned and packaged goods, baking items", 3, 14),
    ("S05", "Ceylon Biscuit & Snack Agency", "Biscuits, snacks, confectionery", 2, 14),
    ("S06", "Town Bakery Supplies", "Daily bread and buns", 1, 0),
    ("S07", "Dambulla Produce Agents", "Vegetables, fruits, coconut", 1, 0),
    ("S08", "Beverage Distributors Lanka", "Tea, coffee, soft drinks, water", 2, 14),
    ("S09", "Kurunegala Egg Farm Supply", "Eggs", 1, 7),
    ("S10", "Home & Personal Care Distributors", "Household and personal-care products", 4, 30),
]

SOFTWARE_PRODUCT_LEAD_OVERRIDE = {"Fresh Milk 1L": 1, "Yoghurt Cup 80g": 1, "Curd Pot 400ml": 1}

QTY_DIST = {  # values, probabilities
    "kg_loose": ([0.25, 0.5, 1, 1.5, 2, 2.5, 3, 5, 10], [.04, .12, .28, .10, .20, .05, .10, .08, .03]),
    "kg_veg": ([0.25, 0.5, 1, 1.5, 2, 3], [.10, .25, .30, .10, .15, .10]),
    "pack": ([1, 2, 3, 4, 6, 12], [.55, .22, .10, .06, .05, .02]),
    "small": ([1, 2, 3, 4, 6, 10], [.40, .25, .12, .10, .08, .05]),
    "eggs": ([1, 2, 3, 4, 6, 10, 12, 30], [.15, .20, .08, .10, .18, .12, .10, .07]),
    "coconut": ([1, 2, 3, 4, 5, 10], [.35, .30, .15, .10, .07, .03]),
}

CATS = [RG, PD, FB, SW, TB, DE, OS, CP, BS, BK, VF, HH]

FULL_MOONS = ["2025-12-04", "2026-01-03", "2026-02-01", "2026-03-03", "2026-04-02", "2026-05-01",
              "2026-05-31", "2026-06-29", "2026-07-29", "2026-08-28", "2026-09-26", "2026-10-26",
              "2026-11-24", "2026-12-24"]  # approximate; Poya may fall a day later
HOLIDAYS = {
    "2025-12-25": "Christmas Day", "2026-01-01": "New Year's Day", "2026-01-15": "Thai Pongal",
    "2026-02-04": "Independence Day", "2026-02-15": "Maha Sivarathri", "2026-03-21": "Eid al-Fitr (approx)",
    "2026-04-03": "Good Friday (approx)", "2026-04-13": "Sinhala & Tamil New Year Eve",
    "2026-04-14": "Sinhala & Tamil New Year", "2026-05-01": "May Day / Vesak (approx)",
    "2026-05-27": "Eid al-Adha (approx)", "2026-11-08": "Deepavali (approx)",
}
CLOSED_DAYS = {"2026-04-13", "2026-04-14"}


def rnd_price(x):
    if x < 60:
        return float(round(x))
    if x < 1000:
        return float(round(x / 5) * 5)
    return float(round(x / 10) * 10)


class Prod:
    __slots__ = ("idx", "sku", "name", "cat", "unit", "cost0", "price0", "sup", "base", "shelf", "case",
                 "qkey", "qv", "qp", "avgq", "grain", "batched", "stock", "batches", "hist", "on_order",
                 "lead", "ss_days", "cycle", "pm", "price", "cost", "promo", "dowkey", "ret_p")


def build_products(rng, nd, scale, sup_lead):
    prods = []
    counters = {}
    for i, (cat, name, unit, cost, price, sup, base, shelf, case) in enumerate(CATALOG):
        p = Prod()
        counters[cat] = counters.get(cat, 0) + 1
        p.idx, p.sku = i, f"{PREFIX[cat]}-{counters[cat]:04d}"
        p.name, p.cat, p.unit, p.cost0, p.price0, p.sup = name, cat, unit, cost, price, sup
        p.base, p.shelf, p.case = base * scale, shelf, case
        if unit == "kg":
            p.qkey = "kg_veg" if cat == VF else "kg_loose"
        elif name == "Eggs (each)":
            p.qkey = "eggs"
        elif name == "Coconut":
            p.qkey = "coconut"
        elif unit == "each":
            p.qkey = "small"
        else:
            p.qkey = "pack"
        p.qv = np.array(QTY_DIST[p.qkey][0], dtype=float)
        p.qp = np.array(QTY_DIST[p.qkey][1], dtype=float)
        p.qp /= p.qp.sum()
        p.avgq = float((p.qv * p.qp).sum())
        p.grain = 0.25 if unit == "kg" else 1.0
        p.batched = shelf <= 60
        p.lead = SOFTWARE_PRODUCT_LEAD_OVERRIDE.get(name, sup_lead[sup])
        p.ss_days = float(rng.uniform(0.35, 0.7) if cat == BK else (rng.uniform(0.3, 0.8) if cat == VF else rng.uniform(0.3, 1.4)))
        p.cycle = 1 if shelf <= 3 else (2 if shelf <= 7 else (3 if shelf <= 30 else 5))
        p.dowkey = cat in (BK, VF)
        p.hist = deque(maxlen=14)
        p.on_order = []
        p.batches = deque()
        p.stock = 0.0
        p.ret_p = 0.004
        prods.append(p)
    return prods


def build_price_series(rng, prods, nd):
    for p in prods:
        f = np.ones(nd)
        if p.cat == VF:
            wk = nd // 7 + 2
            w = np.zeros(wk)
            for k in range(1, wk):
                w[k] = 0.8 * w[k - 1] + rng.normal(0, 0.07)
            f = np.exp(w[np.arange(nd) // 7]) * (1 + 0.06 * np.arange(nd) / nd)
        else:
            nsteps = rng.choice([0, 1, 2], p=[.35, .40, .25])
            for _ in range(nsteps):
                t = int(rng.integers(20, nd - 20))
                f[t:] *= 1 + rng.uniform(0.02, 0.07)
        lagged = np.concatenate([np.full(7, f[0]), f[:-7]])
        price = np.array([rnd_price(p.price0 * x) for x in f])
        cost = np.array([rnd_price(p.cost0 * x) for x in lagged])
        price = np.maximum(price, cost + (1 if p.price0 < 60 else 5))
        p.price, p.cost = price, cost


def build_calendar(start, nd):
    days = [start + timedelta(i) for i in range(nd)]
    full = {date.fromisoformat(x) for x in FULL_MOONS}
    rows = []
    for d in days:
        iso = d.isoformat()
        rows.append(dict(date=iso, day_of_week=d.strftime("%A"), is_weekend=int(d.weekday() >= 5),
                         is_poya=int(d in full), is_public_holiday=int(iso in HOLIDAYS or d in full),
                         holiday_name=HOLIDAYS.get(iso, "Poya (approx)" if d in full else ""),
                         is_shop_closed=int(iso in CLOSED_DAYS)))
    return days, pd.DataFrame(rows)


def build_cat_mult(days):
    nd = len(days)
    idx = {d: i for i, d in enumerate(days)}
    m = {c: np.ones(nd) for c in CATS}

    def bump(cats, d0, d1, f):
        a, b = date.fromisoformat(d0), date.fromisoformat(d1)
        for c in (CATS if cats == "all" else cats):
            for i, d in enumerate(days):
                if a <= d <= b:
                    m[c][i] *= f

    # Sinhala & Tamil New Year build-up (ramps up to peak on Apr 12), quiet after reopening
    ny = {FB: 2.0, SW: 1.6, OS: 1.5, BS: 1.6, DE: 1.4, RG: 1.3, PD: 1.3, TB: 1.3, VF: 1.3, CP: 1.1,
          BK: 1.0, HH: 1.15}
    a = date(2026, 4, 2)
    for c, f in ny.items():
        for i, d in enumerate(days):
            if date(2026, 4, 3) <= d <= date(2026, 4, 12):
                m[c][i] *= 1 + (f - 1) * (d - a).days / 10.0
            elif date(2026, 4, 15) <= d <= date(2026, 4, 17):
                m[c][i] *= 0.8
    bump([DE, FB, BS, SW, TB, OS], "2025-12-17", "2025-12-24", 1.30)       # Christmas
    bump([TB, BS], "2025-12-30", "2026-01-01", 1.20)                       # New Year's Eve
    bump([RG, SW, DE], "2026-01-10", "2026-01-14", 1.15)                   # Thai Pongal
    bump([DE, RG, OS], "2026-03-15", "2026-03-20", 1.15)                   # Eid al-Fitr
    bump([BS, FB, DE, OS], "2026-11-01", "2026-11-07", 1.15)               # Deepavali sweets
    bump([TB], "2026-03-01", "2026-04-30", 1.20)                           # hot season drinks
    bump([TB, CP], "2026-05-10", "2026-06-20", 1.08)                       # SW monsoon
    bump([TB, CP], "2026-10-10", "2026-11-27", 1.08)                       # inter-monsoon rains
    bump([TB, BS, SW, PD], "2026-05-01", "2026-05-01", 1.25)               # Vesak dansal
    bump([TB, BS, SW, PD], "2026-05-31", "2026-05-31", 1.10)
    full = {date.fromisoformat(x) for x in FULL_MOONS}
    for i, d in enumerate(days):
        if d in full:
            for c in CATS:
                m[c][i] *= 0.92
    for c in CATS:
        for d in map(date.fromisoformat, CLOSED_DAYS):
            if d in idx:
                m[c][idx[d]] = 0.0
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../../data")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--start", default="2025-11-28")
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--scale", type=float, default=0.75, help="overall volume multiplier")
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    start = date.fromisoformat(a.start)
    ND = a.days
    raw_dir = os.path.join(a.out, "raw", "original_shop_files")
    gt_dir = os.path.join(a.out, "documentation", "synthetic_ground_truth")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(gt_dir, exist_ok=True)
    os.makedirs(os.path.join(a.out, "processed"), exist_ok=True)

    sup_lead = {s[0]: s[3] for s in SUPPLIERS}
    prods = build_products(rng, ND, a.scale, sup_lead)
    sku_idx = {p.sku: p for p in prods}
    name_idx = {p.name: p for p in prods}
    build_price_series(rng, prods, ND)
    days, cal = build_calendar(start, ND)
    closed = cal["is_shop_closed"].values.astype(bool)
    catm = build_cat_mult(days)

    # ---- per-product seasonality + promos --------------------------------
    dow_w = np.array([0.95, 0.88, 0.88, 0.92, 1.08, 1.25, 1.12])
    dow_arr = np.array([d.weekday() for d in days])
    dom = np.array([1.15 if d.day <= 7 else (1.03 if d.day <= 14 else (0.97 if d.day <= 24 else 0.90)) for d in days])
    growth = 1 + 0.00025 * np.arange(ND)
    for p in prods:
        p.pm = np.ones(ND)
        p.promo = np.zeros(ND)
    for p in prods:
        if "Water" in p.name or "Cola" in p.name or "Cordial" in p.name or "Soda" in p.name:
            hot = np.array([1.15 if d.month in (3, 4, 5) else 1.0 for d in days])
            p.pm *= hot
    promo_pool = [p for p in prods if p.cat not in (VF, BK) and p.shelf > 14]
    promos = []
    for _ in range(36):
        p = promo_pool[int(rng.integers(len(promo_pool)))]
        s = int(rng.integers(10, ND - 10))
        disc = int(rng.choice([5, 10, 10, 15]))
        p.promo[s:s + 7] = disc
        promos.append((p.sku, days[s].isoformat(), days[min(s + 6, ND - 1)].isoformat(), disc))
    owner_ahead = {}
    # special events -------------------------------------------------------
    d_wedding = days.index(date(2026, 2, 14)) if date(2026, 2, 14) in days else None
    wedding = {"Nadu Rice (loose)": 40, "Red Onion (loose)": 15, "Potato (loose)": 12, "Coconut": 40,
               "White Sugar (loose)": 20, "Red Dhal (loose)": 10, "Coconut Oil 1L": 6, "Eggs (each)": 120}
    d_fridge = days.index(date(2026, 6, 18)) if date(2026, 6, 18) in days else None
    dairy_fresh = {"Fresh Milk 1L", "Yoghurt Cup 80g", "Curd Pot 400ml"}
    d_price_err = date(2026, 8, 5)
    cc_window = (date(2026, 9, 8), date(2026, 9, 21))
    shrink_dates = {date(2026, 7, 5) + timedelta(7 * k) for k in range(9)}

    # ---- initial stock ---------------------------------------------------
    for p in prods:
        q = math.ceil(p.base * (p.lead + 5) / p.case) * p.case
        if p.batched:
            p.batches.append([0, float(q)])
        else:
            p.stock = float(q)

    def total(p):
        return round(sum(b[1] for b in p.batches), 4) if p.batched else round(p.stock, 4)

    def consume(p, q):
        if p.batched:
            left = q
            while left > 1e-9 and p.batches:
                b = p.batches[0]
                t = min(b[1], left)
                b[1] = round(b[1] - t, 4)
                left = round(left - t, 4)
                if b[1] <= 1e-9:
                    p.batches.popleft()
        else:
            p.stock = round(p.stock - q, 4)

    def add_stock(p, q, d):
        if p.batched:
            p.batches.append([d, float(q)])
        else:
            p.stock = round(p.stock + q, 4)

    # ---- simulation ------------------------------------------------------
    stock_rows, waste_rows, ret_rows, sale_rows, truth_rows = [], [], [], [], []
    purchases, po_delay, po_ids = [], {}, {}
    ret_q = {}
    inv_counter = 0
    line_counter = 0
    ret_counter = 0
    anomalies = []
    hours = np.arange(6, 22)
    hw = np.array([2, 9, 8, 6, 5, 5, 7, 6, 4, 4, 6, 9, 11, 10, 6, 2], dtype=float)
    hw /= hw.sum()

    def open_day_on_or_after(i):
        while i < ND and closed[i]:
            i += 1
        return i

    price_err_left = 3
    for d in range(ND):
        dt = days[d]
        iso = dt.isoformat()
        day_lines, bulk_lines = [], []
        for p in prods:
            opening = total(p)
            received = returned = wastage = adjust = 0.0
            # arrivals
            for o in [o for o in p.on_order if o["arr"] <= d]:
                p.on_order.remove(o)
                add_stock(p, o["qty_rec"], d)
                received += o["qty_rec"]
            # returns restocked
            for (pi, q) in ret_q.pop((d, p.idx), []):
                add_stock(p, q, d)
                returned += q
            # expiry
            if p.batched:
                if d_fridge is not None and d == d_fridge and p.name in dairy_fresh:
                    q = total(p)
                    if q > 0:
                        waste_rows.append((iso, p.sku, q, "refrigeration_failure", q * p.cost[d]))
                        wastage += q
                        p.batches.clear()
                        anomalies.append(("wastage_spike", iso, iso, p.sku, "Fridge failure: all fresh dairy stock written off"))
                while p.batches and d - p.batches[0][0] >= p.shelf:
                    b = p.batches.popleft()
                    if b[1] > 1e-9:
                        waste_rows.append((iso, p.sku, b[1], "expired", b[1] * p.cost[d]))
                        wastage += b[1]
            # ---- demand & sales ----
            demand = sold = 0.0
            lines = []
            if not closed[d]:
                mult = dow_w[dow_arr[d]] ** (1.4 if p.dowkey else 1.0)
                promo_up = 1 + 0.02 * p.promo[d] + (0.2 if p.promo[d] > 0 else 0.0)
                mu = p.base * mult * dom[d] * catm[p.cat][d] * p.pm[d] * promo_up * growth[d]
                lam = mu * rng.gamma(10, 0.1)
                n = rng.poisson(lam / p.avgq)
                qtys = list(rng.choice(p.qv, size=n, p=p.qp)) if n else []
                bulk_q = wedding.get(p.name, 0) if (d_wedding is not None and d == d_wedding) else 0
                avail = total(p)
                if bulk_q:
                    demand += bulk_q
                    t = math.floor(min(bulk_q, avail) / p.grain) * p.grain
                    if t > 0:
                        consume(p, t)
                        avail = round(avail - t, 4)
                        sold += t
                        bulk_lines.append((p, float(t)))
                        anomalies.append(("bulk_purchase", iso, iso, p.sku, f"Event/wedding order of {t} {p.unit}"))
                for q in qtys:
                    demand += q
                    t = math.floor(min(q, avail) / p.grain) * p.grain
                    if t > 0:
                        consume(p, t)
                        avail = round(avail - t, 4)
                        sold += t
                        lines.append((p, float(t)))
                p.hist.append(sold)
            day_lines.extend(lines)
            # random damage, unexplained loss, stock-take adjustment
            if not closed[d]:
                avail = total(p)
                if rng.random() < 0.006 and avail >= p.grain:
                    q = min(avail, p.grain * (1 if rng.random() < 0.7 else 2))
                    consume(p, q)
                    wastage += q
                    waste_rows.append((iso, p.sku, q, "damaged" if p.unit != "kg" else "spillage", q * p.cost[d]))
                if p.name == "Chocolate Bar 30g" and dt in shrink_dates:
                    q = min(total(p), 3.0)
                    if q > 0:
                        consume(p, q)
                        wastage += q
                        waste_rows.append((iso, p.sku, q, "unexplained_loss", q * p.cost[d]))
                        if dt == date(2026, 7, 5):
                            anomalies.append(("repeated_loss", "2026-07-05", "2026-08-30", p.sku, "Weekly Sunday stock loss of 3 units"))
                if rng.random() < 0.0015:
                    q = p.grain * int(rng.integers(1, 4))
                    if rng.random() < 0.5:
                        add_stock(p, q, d)
                        adjust += q
                    else:
                        q = min(q, total(p))
                        if q > 0:
                            consume(p, q)
                            adjust -= q
            closing = total(p)
            stock_rows.append((iso, p.sku, opening, received, returned, round(sold, 4), round(wastage, 4), adjust, closing))
            lost = max(0.0, demand - sold)
            truth_rows.append((iso, p.sku, round(demand, 4), round(sold, 4), round(lost, 4),
                               int(lost > 1e-9), p.price[d], p.promo[d], int(closed[d])))
            # ---- reorder at end of day ----
            if not closed[d] and d < ND - 1:
                avg = (sum(p.hist) / len(p.hist)) if len(p.hist) >= 3 else p.base
                eff_lead = max(0, p.lead - 1) if p.shelf <= 7 else p.lead  # perishables: order arrives before next demand
                horizon = eff_lead + p.cycle
                ahead = catm[p.cat][d + 1:d + 1 + horizon]
                ahead = ahead[ahead > 0]
                look = float(ahead.mean()) if len(ahead) else 1.0
                avg_adj = avg * (0.2 + 0.8 * look) if look > 1 else avg
                pos = total(p) + sum(o["qty"] for o in p.on_order)
                rop = avg_adj * (eff_lead + p.ss_days) + 0.5 * avg_adj
                target = avg_adj * (eff_lead + p.cycle + p.ss_days)
                if pos <= (target if p.shelf <= 7 else rop):
                    q = math.ceil((target - pos) / p.case) * p.case
                    if q > 0:
                        key = (p.sup, d)
                        if key not in po_delay:
                            po_delay[key] = int(rng.integers(1, 4)) if rng.random() < 0.08 else 0
                            po_ids[key] = f"PO{len(po_ids) + 1:06d}"
                        arr = open_day_on_or_after(d + p.lead + po_delay[key])
                        short = rng.random() < 0.04
                        qty_rec = float(max(p.case, math.floor(q * rng.uniform(0.85, 0.97) / p.case) * p.case)) if short else float(q)
                        ucost = round(p.cost[d] * (1 + rng.uniform(-0.01, 0.01)), 2)
                        rec = dict(purchase_id=po_ids[key], order_date=iso, received_date=(days[arr].isoformat() if arr < ND else ""),
                                   supplier_id=p.sup, sku=p.sku, quantity_ordered=float(q),
                                   quantity_received=(qty_rec if arr < ND else ""), unit_cost=ucost,
                                   line_total=(round(qty_rec * ucost, 2) if arr < ND else ""),
                                   status="received" if arr < ND else "pending")
                        purchases.append(rec)
                        p.on_order.append(dict(arr=arr, qty=float(q), qty_rec=qty_rec))

        # ---- assemble invoices for the day ----
        if not closed[d] and (day_lines or bulk_lines):
            perm = rng.permutation(len(day_lines))
            shuffled = [day_lines[i] for i in perm]
            groups, i = [], 0
            while i < len(shuffled):
                k = 1 + int(rng.poisson(2.0))
                groups.append(shuffled[i:i + k])
                i += k
            n_g = len(groups)
            hh = rng.choice(hours, size=n_g, p=hw)
            mm = rng.integers(0, 60, size=n_g)
            mm = np.where(hh == 6, 30 + mm // 2, mm)
            mm = np.where(hh == 21, mm // 2, mm)
            ss = rng.integers(0, 60, size=n_g)
            order = np.lexsort((ss, mm, hh))
            seq = [(f"{iso} {int(hh[j]):02d}:{int(mm[j]):02d}:{int(ss[j]):02d}", gi) for gi, j in enumerate(order)]
            all_groups = groups + ([bulk_lines] if bulk_lines else [])
            if bulk_lines:
                seq.append((f"{iso} 10:40:00", n_g))
                seq.sort(key=lambda x: x[0])
            for t, gidx in seq:
                inv_counter += 1
                inv_id = f"INV{inv_counter:06d}"
                hour = int(t[11:13])
                if dt.weekday() >= 5 and rng.random() < 0.3:
                    cashier = "CSH03"
                else:
                    cashier = "CSH01" if hour < 14 else "CSH02"
                pay = rng.choice(["cash", "card", "lankaqr", "credit"], p=[.74, .14, .09, .03])
                merged = {}
                for (p, q) in all_groups[gidx]:
                    merged[p.idx] = merged.get(p.idx, 0.0) + q
                for pidx, q in merged.items():
                    p = prods[pidx]
                    line_counter += 1
                    price = float(p.price[d])
                    disc = float(p.promo[d])
                    if disc == 0 and rng.random() < 0.01:
                        disc = 5.0
                    if dt == d_price_err and p.name == "Milk Powder 400g" and price_err_left > 0:
                        price = 118.0
                        price_err_left -= 1
                        anomalies.append(("price_error", iso, iso, p.sku, f"{inv_id}: unit price recorded as 118 instead of ~1180"))
                    lt = round(q * price * (1 - disc / 100.0), 2)
                    sale_rows.append((f"L{line_counter:07d}", inv_id, t, p.sku, p.name, q, p.unit, price, disc, lt, cashier, pay))
                    # returns
                    pr = p.ret_p
                    if p.name == "Cream Crackers 190g" and cc_window[0] <= dt <= cc_window[1]:
                        pr = 0.18
                    if rng.random() < pr:
                        rq = float(min(q, max(p.grain, math.floor(q * rng.uniform(0.3, 1.0) / p.grain) * p.grain)))
                        reason = rng.choice(["damaged", "expired", "wrong_item", "changed_mind"], p=[.35, .15, .20, .30])
                        if p.name == "Cream Crackers 190g" and cc_window[0] <= dt <= cc_window[1]:
                            reason = "damaged"
                        rd = d + int(rng.integers(1, 5))
                        if rd < ND:
                            restock = reason in ("wrong_item", "changed_mind") and p.shelf > 60
                            ret_counter += 1
                            ret_rows.append((f"R{ret_counter:05d}", days[rd].isoformat(), inv_id, p.sku, rq,
                                             round(rq * price * (1 - disc / 100.0), 2), reason, int(restock)))
                            if restock:
                                ret_q.setdefault((rd, p.idx), []).append((p.idx, rq))
    anomalies.append(("return_spike", cc_window[0].isoformat(), cc_window[1].isoformat(),
                      name_idx["Cream Crackers 190g"].sku, "Unusually high 'damaged' returns (bad batch)"))
    anomalies.append(("missing_sales_days", "2026-03-09", "2026-03-09", "ALL", "POS export missing this whole day (stock file still has sales)"))
    anomalies.append(("missing_sales_days", "2026-07-22", "2026-07-22", "ALL", "POS export missing this whole day (stock file still has sales)"))

    # ---- master data frames ---------------------------------------------
    products_df = pd.DataFrame([dict(sku=p.sku, product_name=p.name, category=p.cat, unit=p.unit,
                                     cost_price=float(p.cost[-1]), selling_price=float(p.price[-1]),
                                     supplier_id=p.sup, shelf_life_days=p.shelf, case_size=p.case,
                                     is_perishable=int(p.shelf <= 30)) for p in prods])
    suppliers_df = pd.DataFrame(SUPPLIERS, columns=["supplier_id", "supplier_name", "products_supplied",
                                                    "typical_lead_time_days", "payment_terms_days"])
    ph = []
    for p in prods:
        last = None
        for d in range(ND):
            cur = (float(p.price[d]), float(p.cost[d]))
            if cur != last:
                ph.append((p.sku, days[d].isoformat(), cur[0], cur[1]))
                last = cur
    price_hist_df = pd.DataFrame(ph, columns=["sku", "effective_date", "selling_price", "cost_price"])

    sales_clean = pd.DataFrame(sale_rows, columns=["sale_line_id", "invoice_id", "sale_datetime", "sku",
                                                   "product_name", "quantity", "unit", "unit_price",
                                                   "discount_pct", "line_total", "cashier_id", "payment_method"])
    purchases_df = pd.DataFrame(purchases)
    stock_df = pd.DataFrame(stock_rows, columns=["date", "sku", "opening_stock", "received_qty", "returned_to_stock_qty",
                                                 "sold_qty", "wastage_qty", "adjustment_qty", "closing_stock"])
    waste_df = pd.DataFrame(waste_rows, columns=["date", "sku", "quantity", "reason", "estimated_cost_value"])
    waste_df["estimated_cost_value"] = waste_df["estimated_cost_value"].round(2)
    waste_df.insert(0, "wastage_id", [f"W{i + 1:05d}" for i in range(len(waste_df))])
    returns_df = pd.DataFrame(ret_rows, columns=["return_id", "return_date", "invoice_id", "sku", "quantity",
                                                 "refund_amount", "reason", "restocked"])
    truth_df = pd.DataFrame(truth_rows, columns=["date", "sku", "true_demand_qty", "sold_qty", "lost_qty",
                                                 "stockout_flag", "unit_price", "promo_discount_pct", "shop_closed"])
    anomalies_df = pd.DataFrame(anomalies, columns=["type", "date_from", "date_to", "sku", "description"]).drop_duplicates()

    # ---- inject realistic dirt into the sales export -------------------
    sales = sales_clean.copy()
    key = []
    missing_days = {"2026-03-09", "2026-07-22"}
    mask = sales["sale_datetime"].str[:10].isin(missing_days)
    sales = sales[~mask].reset_index(drop=True)
    for md in sorted(missing_days):
        key.append(("", "missing_day", "sale_datetime", md, "", "Entire day absent from POS export"))
    n = len(sales)
    pool = list(rng.permutation(n))
    taken = {}

    def take(frac):
        k = int(n * frac)
        out = [pool.pop() for _ in range(k)]
        return out

    sales["_ord"] = np.arange(n, dtype=float)
    sales["unit_price"] = sales["unit_price"].astype(float)
    sales["quantity"] = sales["quantity"].astype(float)
    dup_idx = take(0.004)
    name_idx_l = take(0.005)
    nosku_idx = take(0.0015)
    neg_idx = take(0.001)
    zero_idx = take(0.0004)
    typo_idx = take(0.0008)
    noprice_idx = take(0.0025)
    datefmt_idx = take(0.006)
    nocash_idx = take(0.003)
    nopay_idx = take(0.002)

    def tr_name(s):
        c = int(rng.integers(0, 5))
        if c == 0:
            return s.upper()
        if c == 1:
            return s.lower()
        if c == 2:
            return "  " + s.replace(" ", "  ", 1) + " "
        if c == 3:
            return s.replace("(loose)", "").replace("  ", " ").strip()
        return s.replace("1kg", "1 kg").replace("g", "g.", 1) if "g" in s else s + "."

    for i in name_idx_l:
        o = sales.at[i, "product_name"]
        nv = tr_name(o)
        sales.at[i, "product_name"] = nv
        key.append((sales.at[i, "sale_line_id"], "inconsistent_product_name", "product_name", o, nv, ""))
    for i in nosku_idx:
        key.append((sales.at[i, "sale_line_id"], "missing_sku", "sku", sales.at[i, "sku"], "", "Recover via product_name"))
        sales.at[i, "sku"] = np.nan
    for i in neg_idx:
        q, lt = sales.at[i, "quantity"], sales.at[i, "line_total"]
        sales.at[i, "quantity"], sales.at[i, "line_total"] = -q, -lt
        key.append((sales.at[i, "sale_line_id"], "negative_quantity", "quantity", q, -q, "Probably a return keyed as a sale"))
    for i in zero_idx:
        q = sales.at[i, "quantity"]
        sales.at[i, "quantity"], sales.at[i, "line_total"] = 0.0, 0.0
        key.append((sales.at[i, "sale_line_id"], "zero_quantity", "quantity", q, 0, ""))
    for i in typo_idx:
        q, price, disc = sales.at[i, "quantity"], sales.at[i, "unit_price"], sales.at[i, "discount_pct"]
        nq = q * 10
        sales.at[i, "quantity"] = nq
        sales.at[i, "line_total"] = round(nq * price * (1 - disc / 100.0), 2)
        key.append((sales.at[i, "sale_line_id"], "quantity_typo_x10", "quantity", q, nq, "Outlier"))
    for i in noprice_idx:
        key.append((sales.at[i, "sale_line_id"], "missing_unit_price", "unit_price", sales.at[i, "unit_price"], "", "Recover from line_total/price_history"))
        sales.at[i, "unit_price"] = np.nan
    for i in datefmt_idx:
        o = sales.at[i, "sale_datetime"]
        dtm = datetime.strptime(o, "%Y-%m-%d %H:%M:%S")
        nv = dtm.strftime("%d/%m/%Y %H:%M")
        sales.at[i, "sale_datetime"] = nv
        key.append((sales.at[i, "sale_line_id"], "mixed_date_format", "sale_datetime", o, nv, "dd/mm/yyyy"))
    for i in nocash_idx:
        key.append((sales.at[i, "sale_line_id"], "missing_cashier", "cashier_id", sales.at[i, "cashier_id"], "", ""))
        sales.at[i, "cashier_id"] = np.nan
    for i in nopay_idx:
        key.append((sales.at[i, "sale_line_id"], "missing_payment_method", "payment_method", sales.at[i, "payment_method"], "", ""))
        sales.at[i, "payment_method"] = np.nan
    dups = sales.loc[dup_idx].copy()
    dups["_ord"] = dups["_ord"] + 0.5
    start_id = line_counter
    new_ids = []
    for j, i in enumerate(dup_idx):
        nid = f"L{start_id + 1 + j:07d}"
        new_ids.append(nid)
        key.append((nid, "duplicate_line", "sale_line_id", sales.at[i, "sale_line_id"], nid, "Duplicate of the original line"))
    dups["sale_line_id"] = new_ids
    sales = pd.concat([sales, dups]).sort_values("_ord", kind="stable").drop(columns="_ord").reset_index(drop=True)
    key_df = pd.DataFrame(key, columns=["sale_line_id", "issue_type", "field", "original_value", "injected_value", "note"])

    # ---- write files -----------------------------------------------------
    cal.to_csv(os.path.join(raw_dir, "calendar_holidays.csv"), index=False)
    products_df.to_csv(os.path.join(raw_dir, "products_original.csv"), index=False)
    suppliers_df.to_csv(os.path.join(raw_dir, "suppliers_original.csv"), index=False)
    price_hist_df.to_csv(os.path.join(raw_dir, "price_history_original.csv"), index=False)
    sales.to_csv(os.path.join(raw_dir, "sales_original.csv"), index=False)
    purchases_df.to_csv(os.path.join(raw_dir, "purchases_original.csv"), index=False)
    stock_df.to_csv(os.path.join(raw_dir, "stock_original.csv"), index=False)
    waste_df.to_csv(os.path.join(raw_dir, "wastage_original.csv"), index=False)
    returns_df.to_csv(os.path.join(raw_dir, "returns_original.csv"), index=False)
    truth_df.to_csv(os.path.join(gt_dir, "true_demand_daily.csv"), index=False)
    key_df.to_csv(os.path.join(gt_dir, "injected_data_issues_answer_key.csv"), index=False)
    anomalies_df.to_csv(os.path.join(gt_dir, "injected_business_anomalies.csv"), index=False)
    pd.DataFrame(promos, columns=["sku", "promo_start", "promo_end", "discount_pct"]).to_csv(
        os.path.join(gt_dir, "promotions_schedule.csv"), index=False)

    print(f"products={len(products_df)} suppliers={len(suppliers_df)} days={ND}")
    print(f"invoices={inv_counter} clean_lines={len(sales_clean)} sales_original_rows={len(sales)}")
    print(f"purchase_lines={len(purchases_df)} wastage_rows={len(waste_df)} returns={len(returns_df)}")
    print(f"stockout product-days: {truth_df.loc[truth_df.shop_closed == 0, 'stockout_flag'].mean():.2%}")
    print(f"injected issues: {len(key_df)}")


if __name__ == "__main__":
    main()
