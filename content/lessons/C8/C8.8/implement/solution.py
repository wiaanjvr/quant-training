import numpy as np
import pandas as pd


def momentum_scores(monthly, lookback=6, skip=1):
    """Each asset's return from `lookback` month ends ago to `skip` month ends ago, at every month end."""
    return monthly.shift(skip) / monthly.shift(lookback) - 1


def _next_returns(monthly):
    return monthly.pct_change(fill_method=None).shift(-1)


def xs_momentum(scores, monthly, n=12):
    """Top n minus bottom n by score, equal weights, earned over the next month; indexed by the month earned."""
    nxt = _next_returns(monthly)
    out = {}
    for k in range(len(scores.index) - 1):
        s = scores.iloc[k]
        if s.isna().any():
            continue
        rank = s.rank(method="first")
        r = nxt.iloc[k]
        out[scores.index[k + 1]] = r[rank > len(s) - n].mean() - r[rank <= n].mean()
    return pd.Series(out, dtype=float)


def ts_momentum(scores, monthly):
    """Each asset long 1/N if its own score is positive, short 1/N if negative, earned over the next month."""
    nxt = _next_returns(monthly)
    out = {}
    for k in range(len(scores.index) - 1):
        s = scores.iloc[k]
        if s.isna().any():
            continue
        out[scores.index[k + 1]] = float((np.sign(s) / len(s) * nxt.iloc[k]).sum())
    return pd.Series(out, dtype=float)


def ar1_half_life(x):
    """AR(1) by OLS with an intercept, and the half-life ln(0.5) / ln(phi) of a deviation."""
    x = np.array(x, dtype=float)
    X = np.column_stack([np.ones(len(x) - 1), x[:-1]])
    phi = float(np.linalg.lstsq(X, x[1:], rcond=None)[0][1])
    if phi >= 1:
        half = float("inf")
    elif phi <= 0:
        half = float("nan")
    else:
        half = float(np.log(0.5) / np.log(phi))
    return {"phi": phi, "half_life": half}


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
usd = prices * fx.reindex(prices.index)[currency[prices.columns]].to_numpy()
monthly = usd.groupby([usd.index.year, usd.index.month]).tail(1)

scores = momentum_scores(monthly, 6, 1)
for name, series in (("Cross-sectional 6-1", xs_momentum(scores, monthly)), ("Time-series 6-1", ts_momentum(scores, monthly))):
    t = series.mean() / series.std(ddof=1) * np.sqrt(len(series))
    print(f"{name}: {12 * series.mean():.4f} a year, t {t:.2f}, {len(series)} months from {series.index[0].date()}")
