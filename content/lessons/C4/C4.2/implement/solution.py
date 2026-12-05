import numpy as np
import pandas as pd


def _simulate(returns, targets, rebalance_dates):
    """Daily portfolio returns and each holding's contribution, with drift between rebalances."""
    target = targets.reindex(returns.columns).to_numpy(dtype=float)
    resets = set(pd.to_datetime(list(rebalance_dates)))
    w, growth = target.copy(), 1.0
    daily, contrib = [], np.zeros(len(target))
    for date, r in zip(returns.index, returns.to_numpy(dtype=float)):
        r_p = float(w @ r)
        daily.append(r_p)
        contrib += growth * w * r          # today's gain as a share of the starting value
        growth *= 1 + r_p
        w = w * (1 + r) / (1 + r_p)        # tonight's drifted weights
        if date in resets:
            w = target.copy()
    return pd.Series(daily, index=returns.index, name="portfolio"), pd.Series(contrib, index=returns.columns)


def portfolio_returns(returns, targets, rebalance_dates):
    """Daily returns of a portfolio that drifts between rebalances and is reset to its targets on rebalance dates."""
    return _simulate(returns, targets, rebalance_dates)[0]


def contributions(returns, targets, rebalance_dates):
    """Each holding's gain over the period as a share of the starting value; they sum to the compound return."""
    return _simulate(returns, targets, rebalance_dates)[1]


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
targets = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
returns = nav[targets.index].pct_change().loc["2025-10-31":"2026-10-30"]
month_ends = returns.index.to_series().groupby([returns.index.year, returns.index.month]).max()
year = portfolio_returns(returns, targets, month_ends)
print(f"balanced model in USD: {(1 + year).prod() - 1:.4f}")
print(contributions(returns, targets, month_ends).round(4))
