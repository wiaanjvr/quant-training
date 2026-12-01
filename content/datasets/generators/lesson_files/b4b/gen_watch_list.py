"""Generator for B4.11's files.

kittiwake_record.csv: twelve month-end returns, November 2025 to October 2026, of the Kittiwake Global Opportunities
Fund (launched October 2025) and its benchmark, the firm's universe index (month-end levels of v1/market/index.csv).
The fund's monthly active return is drawn N(0.015, 0.02); the seed is the first in a fixed range whose sample gives an
annualised mean active return (monthly mean x 12) of 0.180 +- 0.01, a tracking error (monthly sd, ddof=1, x sqrt(12))
of 0.070 +- 0.005, and exactly eleven months of twelve ahead of the benchmark.

watch_list.csv: one row per fund on Eleanor's watch list: months of record, annualised mean active return, annual
tracking error and ongoing charge. Kittiwake's row comes from its record above; Halberd's from v1 month-end NAVs
against the index (35 months, first month dropped) and its 1.40% charge; Thursley's from B4.3's thursley_record.csv
with a charge of 1.20%. The other five are constructed figures for fictional funds, chosen to span short and long
records."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path("/Users/wiaanjvr/Documents/quant-training/content")
level = pd.read_csv(D / "datasets/v1/market/index.csv", parse_dates=["date"]).set_index("date")["level"]
bench = level.resample("ME").last().pct_change().loc["2025-11":"2026-10"].round(4)
assert len(bench) == 12
for seed in range(20261360, 20271360):
    rng = np.random.default_rng(seed)
    active = rng.normal(0.015, 0.02, 12)
    fund = (bench.to_numpy() + active).round(4)
    a = fund - bench.to_numpy()
    if abs(a.mean() * 12 - 0.18) < 0.01 and abs(a.std(ddof=1) * np.sqrt(12) - 0.07) < 0.005 and (a > 0).sum() == 11:
        break
else:
    raise SystemExit("no seed found")
print("seed", seed, a.mean() * 12, a.std(ddof=1) * np.sqrt(12), (a > 0).sum())
record = pd.DataFrame({"month": bench.index.strftime("%Y-%m"), "fund_return": fund, "benchmark_return": bench.to_numpy()})

navs = pd.read_csv(D / "datasets/v1/finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
halberd = (navs["HAEF"].resample("ME").last().pct_change() - level.resample("ME").last().pct_change()).dropna()
thursley = pd.read_csv(D / "lessons/B4/B4.3/files/thursley_record.csv")
thursley = thursley["fund_return"] - thursley["benchmark_return"]


def row(name, active, fee):
    active = np.asarray(active, dtype=float)
    return {"fund": name, "months": len(active), "mean_active": round(active.mean() * 12, 4),
            "tracking_error": round(active.std(ddof=1) * np.sqrt(12), 4), "fee": fee}


rows = [row("Kittiwake Global Opportunities", a, 0.015), row("Halberd Active Equity", halberd, 0.014),
        row("Thursley Global Equity", thursley, 0.012),
        {"fund": "Curlew UK Equity Income", "months": 120, "mean_active": 0.0160, "tracking_error": 0.0350, "fee": 0.009},
        {"fund": "Dunlin Emerging Markets", "months": 60, "mean_active": 0.0450, "tracking_error": 0.0900, "fee": 0.016},
        {"fund": "Sanderling Quality Growth", "months": 96, "mean_active": 0.0240, "tracking_error": 0.0300, "fee": 0.010},
        {"fund": "Plover Absolute Return", "months": 24, "mean_active": -0.0100, "tracking_error": 0.0500, "fee": 0.012},
        {"fund": "Godwit Global Value", "months": 84, "mean_active": 0.0060, "tracking_error": 0.0400, "fee": 0.008}]
watch = pd.DataFrame(rows)
if "--write" in sys.argv:
    for target in sys.argv[sys.argv.index("--write") + 1:]:
        Path(target).mkdir(parents=True, exist_ok=True)
        record.to_csv(Path(target) / "kittiwake_record.csv", index=False, float_format="%.4f")
        watch.to_csv(Path(target) / "watch_list.csv", index=False)
print(record)
print(watch)
