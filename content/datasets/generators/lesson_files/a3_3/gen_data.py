"""Deterministic generator for the A3.3 purpose-built files.

Johannesburg line: AMM closes from prices.csv on JSE business days (SA public holidays removed).
London line: the same company's secondary listing, in GBP: AMM close / ZAR-per-GBP x (1 + small premium),
on London business days (England and Wales bank holidays removed).
ZAR per GBP: usd_per_unit[GBP] / usd_per_unit[ZAR] from fx_rates.csv, 4 dp, every weekday.
"""

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
MARKET = ROOT / "datasets/v1/market"
LESSON = ROOT / "lessons/A3/A3.3"

UK_2026 = ["2026-01-01", "2026-04-03", "2026-04-06", "2026-05-04", "2026-05-25", "2026-08-31", "2026-12-25", "2026-12-28"]
SA_2026 = ["2026-01-01", "2026-04-03", "2026-04-06", "2026-04-27", "2026-05-01", "2026-06-16", "2026-08-10",
           "2026-09-24", "2026-12-16", "2026-12-25"]

for d in UK_2026 + SA_2026:
    assert pd.Timestamp(d).weekday() < 5, d

prices = pd.read_csv(MARKET / "prices.csv", parse_dates=["date"])
amm = prices[prices.ticker == "AMM"].set_index("date")["close"]
fx = pd.read_csv(MARKET / "fx_rates.csv", parse_dates=["date"])
fxw = fx.pivot(index="date", columns="currency", values="usd_per_unit")
zar_per_gbp = (fxw["GBP"] / fxw["ZAR"]).round(4)

rng = np.random.default_rng(20261130)
premium = pd.Series(rng.normal(0.0, 0.003, len(amm)), index=amm.index)
london_all = (amm / zar_per_gbp.reindex(amm.index) * (1 + premium) * 1000).round() / 1000


def window(start, end):
    days = pd.bdate_range(start, end)
    uk = days[~days.isin(pd.to_datetime(UK_2026))]
    sa = days[~days.isin(pd.to_datetime(SA_2026))]
    return days, uk, sa


def write_csv(series, path, column, fmt):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = series.rename(column).to_frame()
    frame.index.name = "date"
    frame.to_csv(path, float_format=fmt, date_format="%Y-%m-%d")


summary = {}

# ---- Explore and Implement: March to May 2026 --------------------------------------------------
days, uk, sa = window("2026-03-02", "2026-05-29")
for folder in [LESSON / "files", LESSON / "implement/files/prices"]:
    write_csv(london_all.loc[uk], folder / "amberley_london.csv", "close", "%.3f")
    write_csv(amm.loc[sa], folder / "amberley_johannesburg.csv", "close", "%.2f")
    write_csv(zar_per_gbp.loc[days], folder / "zar_per_gbp.csv", "zar_per_gbp", "%.4f")
summary["implement"] = {"weekdays": len(days), "london": len(uk), "johannesburg": len(sa)}

# ---- Apply: June to September 2026, London export in pence, day-first dates -----------------------
days, uk, sa = window("2026-06-01", "2026-09-30")
lon_start = pd.bdate_range("2026-06-01", "2026-09-30")
lon_days = lon_start[~lon_start.isin(pd.to_datetime(UK_2026))]
apply_dir = LESSON / "apply/files"
(apply_dir / "exports").mkdir(parents=True, exist_ok=True)
pence = (london_all.loc[lon_days] * 100).round(1)
lines = ["Trade Date,SEDOL,Close (GBp)"]
for date, value in pence.items():
    text = f"{value:,.2f}"
    if "," in text:
        text = f'"{text}"'
    lines.append(f"{date:%d/%m/%Y},0841273,{text}")
(apply_dir / "exports/lse_amberley_2026-06.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
write_csv(amm.loc[sa], apply_dir / "prices/amberley_johannesburg.csv", "close", "%.2f")
write_csv(zar_per_gbp.loc[days], apply_dir / "prices/zar_per_gbp.csv", "zar_per_gbp", "%.4f")
summary["apply"] = {"london_rows": len(lon_days), "johannesburg": len(sa), "weekdays": len(days),
                    "pence_over_1000": int((pence >= 1000).sum())}

# ---- Master: March to September 2026, London as Parquet (date32), sent statements -----------------
days, uk, sa = window("2026-03-02", "2026-09-30")
master_dir = LESSON / "master/files/delivery"
master_dir.mkdir(parents=True, exist_ok=True)
lon = london_all.loc[uk]
pq = pd.DataFrame({"date": [d.date() for d in lon.index], "close": lon.to_numpy()})
pq.to_parquet(master_dir / "amberley_london.parquet", index=False)
write_csv(amm.loc[sa], master_dir / "amberley_johannesburg.csv", "close", "%.2f")
write_csv(zar_per_gbp.loc[days], master_dir / "zar_per_gbp.csv", "zar_per_gbp", "%.4f")

LONDON_SHARES, JSE_SHARES = 24_000, 60_000
jse = amm.loc[sa]
n = min(len(lon), len(jse))
sent = (lon.iloc[:n].to_numpy() * LONDON_SHARES * zar_per_gbp.loc[lon.index[:n]].to_numpy()
        + jse.iloc[:n].to_numpy() * JSE_SHARES)
sent_frame = pd.DataFrame({"statement_date": lon.index[:n].strftime("%Y-%m-%d"), "value_zar": np.round(sent, 2)})
sent_frame.to_csv(master_dir / "sent_statements.csv", index=False, float_format="%.2f")
summary["master"] = {"london": len(lon), "johannesburg": len(jse), "statements": n}

print(json.dumps(summary, indent=1))
