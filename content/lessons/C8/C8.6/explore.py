import numpy as np
import pandas as pd

# The sixty shares' closes, converted to US dollars with the same day's rate (USD per unit).
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
usd = prices * fx.reindex(prices.index)[currency[prices.columns]].to_numpy()
returns = usd.pct_change(fill_method=None).iloc[1:]


def quick_backtest(weights, returns, lag=1):
    """A quick vectorised backtest: weights decided on a row earn the return `lag` rows later, rebalanced every day,
    no drift and no costs. Fine for a first look; C8.6's engine does it properly."""
    held = weights.shift(lag).fillna(0.0)
    return (held * returns).sum(axis=1)


def sharpe(daily):
    """Annualised Sharpe ratio of daily returns (raw, no risk-free rate: a first look only)."""
    return daily.mean() / daily.std(ddof=1) * np.sqrt(252)


# A one-day momentum rule: each day, hold the 15 shares that rose most that day, equal weights.
ranks = returns.rank(axis=1, method="first")
weights = (ranks > 45).astype(float) / 15

honest = quick_backtest(weights, returns, lag=1)
print(f"One-day momentum, traded at the close and held the next day: Sharpe {sharpe(honest):.2f}")
