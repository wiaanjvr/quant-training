"""Generator for B4.8's six_indices.csv: month-end returns, December 2023 to September 2026 (34 months), of six
overlapping market indices built from the v1 universe in US dollars, and of the Ashby Global Equity Fund, a client
holding. Every index is computed from v1/market/prices.csv, fx_rates.csv and FY2025 shares (as index.csv is):
universe (cap-weighted, all sixty; equals index.csv), equal_weight, us_listed (cap-weighted USD shares),
international (cap-weighted GBP, EUR and ZAR shares, in USD), large_cap (the twenty largest at the start) and
cyclical (cap-weighted Consumer Discretionary, Energy, Financials, Industrials, Materials and Technology). Month ends
follow the module convention: resample("ME").last(), first month dropped.

The story is research's model run at the end of August 2026 (33 months) and again when September's figures arrived
(34 months), so the file stops at September. The fund's monthly return is 0.0008 + 1.02 x universe + noise
N(0, 0.006), rounded to 4 places. The seed is the first in a fixed range for which the six-index regression on 33
and on 34 months changes the sign of at least three coefficients, each at least 0.3 in size on both fits, with
lstsq, the normal equations and inv(X'X) agreeing on every sign of both fits."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market")
p = pd.read_csv(D / "prices.csv", parse_dates=["date"])
sec = pd.read_csv(D / "securities.csv").set_index("ticker")
fund = pd.read_csv(D / "fundamentals.csv")
fx = pd.read_csv(D / "fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
close = p.pivot(index="date", columns="ticker", values="close")
usd = pd.DataFrame({t: close[t] * fx[sec.loc[t, "currency"]] for t in close.columns})
shares = fund[fund["fiscal_year"] == 2025].set_index("ticker")["shares_m"]
cap = usd * shares


def cap_index(names):
    level = cap[names].sum(axis=1)
    return level / level.iloc[0] * 1000


first_caps = cap.iloc[0].sort_values(ascending=False)
cyclical_sectors = ["Consumer Discretionary", "Energy", "Financials", "Industrials", "Materials", "Technology"]
levels = pd.DataFrame({
    "universe": cap_index(list(close.columns)),
    "equal_weight": (1 + usd.pct_change().mean(axis=1).fillna(0.0)).cumprod() * 1000,
    "us_listed": cap_index(list(sec.index[sec["currency"] == "USD"])),
    "international": cap_index(list(sec.index[sec["currency"] != "USD"])),
    "large_cap": cap_index(list(first_caps.index[:20])),
    "cyclical": cap_index(list(sec.index[sec["sector"].isin(cyclical_sectors)])),
})
monthly = levels.resample("ME").last().pct_change().dropna().round(4).iloc[:34]
assert len(monthly) == 34 and monthly.index[-1].strftime("%Y-%m") == "2026-09"
X_all = np.column_stack([np.ones(34), monthly.to_numpy()])


def signs(y, X):
    a = np.linalg.lstsq(X, y, rcond=None)[0]
    b = np.linalg.solve(X.T @ X, X.T @ y)
    c = np.linalg.inv(X.T @ X) @ X.T @ y
    assert (np.sign(a) == np.sign(b)).all() and (np.sign(a) == np.sign(c)).all()
    return a


for seed in range(20261280, 20262280):
    rng = np.random.default_rng(seed)
    y = (0.0008 + 1.02 * monthly["universe"].to_numpy() + rng.normal(0, 0.006, 34)).round(4)
    try:
        before, after = signs(y[:33], X_all[:33]), signs(y, X_all)
    except AssertionError:
        continue
    flips = (np.sign(before[1:]) != np.sign(after[1:])) & (np.abs(before[1:]) > 0.3) & (np.abs(after[1:]) > 0.3)
    if flips.sum() >= 3:
        break
print("seed", seed, "flips", flips.sum())
print("before", before.round(3))
print("after ", after.round(3))
out = monthly.copy()
out.insert(0, "ashby_fund", y)
out.index = out.index.strftime("%Y-%m")
out.index.name = "month"
if "--write" in sys.argv:
    target = Path(sys.argv[sys.argv.index("--write") + 1])
    target.mkdir(parents=True, exist_ok=True)
    out.to_csv(target / "six_indices.csv", float_format="%.4f")
print(out.head(3)); print(out.tail(2))
print(out.corr().round(3))
