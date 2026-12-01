import numpy as np
import pandas as pd
from scipy import stats


def horizon_returns(prices, h):
    """Non-overlapping h-day simple returns, between the prices on days 0, h, 2h, ..."""
    return prices.iloc[::h].pct_change().iloc[1:]


def horizon_report(prices, h):
    """The square-root-of-time rule tested on one price series at horizon h."""
    daily = prices.pct_change().iloc[1:]
    longer = horizon_returns(prices, h)
    return {
        "daily_vol": float(daily.std(ddof=1) * np.sqrt(252)),
        "horizon_vol": float(longer.std(ddof=1) * np.sqrt(252 / h)),
        "variance_ratio": float(longer.var(ddof=1) / (h * daily.var(ddof=1))),
        "daily_kurtosis": float(stats.kurtosis(daily)),
        "horizon_kurtosis": float(stats.kurtosis(longer)),
        "iid_kurtosis": float(stats.kurtosis(daily) / h),
        "size_autocorrelation": float(daily.abs().autocorr()),
    }


def regime_volatility(prices, regimes):
    """Annualised volatility of the daily returns in each regime; a return belongs to the regime of its end date."""
    daily = prices.pct_change().iloc[1:]
    labels = regimes.reindex(daily.index)
    return {str(k): float(v * np.sqrt(252)) for k, v in daily.groupby(labels).std(ddof=1).items()}


levels = pd.read_csv("index.csv", index_col="date")["level"]
regimes = pd.read_csv("regimes.csv", index_col="date")["regime"]
for h in (5, 10):
    report = horizon_report(levels, h)
    print(f"h = {h}: " + ", ".join(f"{k} {v:.3f}" for k, v in report.items()))
print({k: round(v, 3) for k, v in regime_volatility(levels, regimes).items()})
