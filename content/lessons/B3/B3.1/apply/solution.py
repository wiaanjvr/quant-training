import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"])
FOUNDATION = ["FLM", "CFA", "QWL", "GWC", "LWO"]


def returns(prices):
    """Simple daily returns, one column per ticker, in date order, without the first date (which has none)."""
    closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    return closes.pct_change().iloc[1:]


def day_space(prices):
    """The sample space: every date that has a return."""
    return set(returns(prices).index)


def bad_days(prices, ticker, threshold):
    """The event: dates on which `ticker` returned `threshold` or less."""
    r = returns(prices)[ticker]
    return set(r.index[r <= threshold])


def share_at_least_one(prices, tickers, threshold):
    """Share of the sample space on which at least one of `tickers` had a bad day."""
    union = set()
    for ticker in tickers:
        union |= bad_days(prices, ticker, threshold)
    return len(union) / len(day_space(prices))


def union_report(prices, tickers, threshold):
    """Observed share of days with at least one bad day, the bounds the axioms allow, and the unconnected figure."""
    days = len(day_space(prices))
    shares = np.array([len(bad_days(prices, t, threshold)) / days for t in tickers])
    return {
        "observed": share_at_least_one(prices, tickers, threshold),
        "lower": float(shares.max()),
        "upper": float(min(1.0, shares.sum())),
        "unconnected": float(1 - np.prod(1 - shares)),
    }


report = union_report(prices, FOUNDATION, -0.02)
union = set().union(*(bad_days(prices, t, -0.02) for t in FOUNDATION))
print(f"Days with at least one fall of 2% or more: {len(union)} of {len(day_space(prices))}")
for key, value in report.items():
    print(f"{key:>12}: {value:.4f}")
