"""Build B1.2's fund look-through files from the v1 market data (run with the sandbox Python)."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
D = ROOT / "datasets/v1/market"
OUT = [ROOT / "lessons/B1/B1.2/apply/files"]

fund = pd.read_csv(D / "fundamentals.csv")
fund = fund[fund.fiscal_year == 2025].set_index("ticker")
prices = pd.read_csv(D / "prices.csv")
last = prices[prices.date == "2026-10-30"].set_index("ticker").close
sec = pd.read_csv(D / "securities.csv").set_index("ticker")
fx = pd.read_csv(D / "fx_rates.csv")
fx = fx[fx.date == "2026-10-30"].set_index("currency").usd_per_unit
usd = sec.currency.map(lambda c: 1.0 if c == "USD" else fx[c])
cap = fund.shares_m * last * usd
index = (cap / cap.sum()).round(6)
index[index.idxmax()] += round(1.0 - index.sum(), 6)  # whole-number millionths that add to exactly one
assert abs(index.sum() - 1.0) < 1e-9

rows = []
for fund_id in ("MWEI", "MWEF"):
    for ticker in sorted(index.index):
        rows.append((fund_id, ticker, f"{index[ticker]:.6f}"))
haef = {"ALD": 0.10, "BWS": 0.08, "VRC": 0.08, "QLN": 0.06, "LKD": 0.07, "WRH": 0.06, "JNF": 0.07, "NGB": 0.06,
        "TMH": 0.05, "ARDM": 0.05, "FLM": 0.06, "CFA": 0.05, "KSC": 0.07, "THB": 0.06, "EMW": 0.05}
assert abs(sum(haef.values()) - 0.97) < 1e-12
cpit = {"ABE": 0.24, "CGP": 0.22, "HBR": 0.20, "LWO": 0.18, "QWL": 0.21, "SRR": 0.15}
assert abs(sum(cpit.values()) - 1.20) < 1e-12
for name, book in (("HAEF", haef), ("CPIT", cpit)):
    for ticker in sorted(book):
        rows.append((name, ticker, f"{book[ticker]:.6f}"))

positions = [
    ("C003", "MWEI", 1_000_000), ("C003", "SGBE", 6_000_000),
    ("C004", "MWEI", 4_000_000), ("C004", "HAEF", 2_000_000), ("C004", "KGLD", 500_000),
    ("C007", "MWEI", 2_500_000), ("C007", "HAEF", 1_200_000), ("C007", "SGBE", 3_000_000), ("C007", "KGLD", 800_000),
    ("C012", "MWEF", 1_500_000), ("C012", "CPIT", 900_000), ("C012", "SGBE", 2_000_000),
    ("C014", "HAEF", 1_800_000), ("C014", "CPIT", 600_000), ("C014", "SGBE", 1_500_000),
    ("C017", "MWEI", 3_200_000), ("C017", "MWEF", 800_000), ("C017", "CPIT", 1_000_000), ("C017", "KGLD", 1_200_000),
    ("C020", "MWEI", 5_000_000), ("C020", "HAEF", 2_500_000),
    ("C022", "MWEF", 2_200_000), ("C022", "SGBE", 900_000), ("C022", "KGLD", 400_000),
]
for out in OUT:
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "fund_holdings.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["fund_id", "ticker", "weight"])
        writer.writerows(rows)
    with open(out / "fund_positions.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["client_id", "fund_id", "value_usd"])
        for client, fund_id, value in positions:
            writer.writerow([client, fund_id, f"{value:.2f}"])
print(len(rows), "holding rows;", len(positions), "positions; PNF weight", index["PNF"])
