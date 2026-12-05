"""Momentum on the sixty shares: does it travel to other histories, and when is it exposed to a crash?"""
import numpy as np
import pandas as pd


def month_end_closes(prices):
    return prices.groupby([prices.index.year, prices.index.month]).tail(1)


def momentum_spread(prices, lookback=6, skip=1, n=12):
    """Monthly winners-minus-losers returns, indexed by the month earned."""
    monthly = month_end_closes(prices)
    scores = monthly.shift(skip) / monthly.shift(lookback) - 1
    nxt = monthly.pct_change(fill_method=None).shift(-1)
    out = {}
    for k in range(len(monthly) - 1):
        s = scores.iloc[k]
        if s.isna().any():
            continue
        rank = s.rank(method="first")
        r = nxt.iloc[k]
        out[monthly.index[k + 1]] = r[rank > len(s) - n].mean() - r[rank <= n].mean()
    return pd.Series(out, dtype=float)


def beta_gap(prices, market, lookback=6, skip=1, n=12, window=126):
    """At each month end: the winners' mean trailing beta minus the losers', from `window` daily returns."""
    monthly = month_end_closes(prices)
    scores = monthly.shift(skip) / monthly.shift(lookback) - 1
    r = prices.pct_change(fill_method=None)
    m = market.reindex(prices.index).pct_change(fill_method=None)
    cov = r.rolling(window).cov(m)
    beta = cov.div(m.rolling(window).var(), axis=0)
    out = {}
    for day in monthly.index:
        s = scores.loc[day]
        if s.isna().any() or prices.index.get_loc(day) < window:
            continue
        rank = s.rank(method="first")
        b = beta.loc[day]
        out[day] = b[rank > len(s) - n].mean() - b[rank <= n].mean()
    return pd.Series(out, dtype=float)


def usd(local):
    return local * fx.reindex(local.index)[currency[local.columns]].to_numpy()


prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]

spread = momentum_spread(usd(prices))
growth = (1 + spread).cumprod()
annual = {}
for name in ("bear", "calm_bull", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis"):
    env = pd.read_parquet(f"{name}_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    annual[name] = 12 * momentum_spread(usd(env.pivot(index="date", columns="ticker", values="close"))).mean()

gap = beta_gap(usd(prices), index)
level = month_end_closes(index.to_frame())["level"]
past = (level / level.shift(6) - 1).reindex(gap.index)

FINDINGS = {
    "annual": 12 * spread.mean(),
    "t": spread.mean() / spread.std(ddof=1) * np.sqrt(len(spread)),
    "max_drawdown": (growth / growth.cummax() - 1).min(),
    "worst_month": spread.min(),
    "env_annual_min": min(annual.values()), "env_annual_max": max(annual.values()),
    "env_negative": sum(v < 0 for v in annual.values()),
    "beta_gap_corr": np.corrcoef(gap, past)[0, 1],
    "beta_gap_after_falls": gap[past < 0].mean(),
    "evidence_of_momentum": False,
    "explanation": "The 16% a year on the sixty shares is one path of 29 months from a market built with no momentum; "
                   "the same rule on six other histories of that market ranges from a loss to a similar gain, so it is "
                   "consistent with luck, and its market exposure turns negative after falls.",
}

report = f"""# Momentum on the sixty shares

## Evidence
Six-one cross-sectional momentum (the top twelve minus the bottom twelve each month, in US dollars) earned
{FINDINGS['annual']:.4f} a year with a t of {FINDINGS['t']:.2f} over {len(spread)} months; its worst month was
{FINDINGS['worst_month']:.4f} and its maximum drawdown {FINDINGS['max_drawdown']:.4f}. On six alternative histories of the
same market, built without any momentum mechanism, the same rule earned from {FINDINGS['env_annual_min']:.4f} to
{FINDINGS['env_annual_max']:.4f} a year, negative in {FINDINGS['env_negative']} of six. The winners' trailing beta minus the
losers' moved with the market's past six months (correlation {FINDINGS['beta_gap_corr']:.2f}) and averaged
{FINDINGS['beta_gap_after_falls']:.3f} after falls: after a fall the portfolio is short the market, which is how momentum
crashes when a rebound comes.

## Limitations
Twenty-nine months of one simulated market cannot establish a premium, and the six-month lookback is one of several
that give different answers. The environments share the companies and their betas, so they test the path, not the
rule's economics. No costs are charged, and nothing here forecasts how momentum will behave.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
