import numpy as np
import pandas as pd
from scipy import stats

KEYS = ["mean", "volatility", "skewness", "excess_kurtosis", "worst", "sd_to_robust"]


def nav_returns(prices):
    """Daily simple returns on NAV: one row per date (the first dropped), one column per fund."""
    table = prices.pivot(index="date", columns="fund_id", values="nav").sort_index()
    return table.pct_change().iloc[1:]


def risk_profile(returns, periods_per_year):
    """Mean, annualised volatility, skewness, excess kurtosis, worst return and the robust ratio of one series."""
    x = np.asarray(returns, dtype=float)
    sd = x.std(ddof=1)
    mad = np.median(np.abs(x - np.median(x)))
    return {
        "mean": float(x.mean()),
        "volatility": float(sd * np.sqrt(periods_per_year)),
        "skewness": float(stats.skew(x)),
        "excess_kurtosis": float(stats.kurtosis(x)),
        "worst": float(x.min()),
        "sd_to_robust": float(sd / (1.4826 * mad)),
    }


def risk_table(returns, periods_per_year):
    """One risk profile per column, highest volatility first."""
    rows = {name: risk_profile(returns[name], periods_per_year) for name in returns.columns}
    table = pd.DataFrame.from_dict(rows, orient="index")[KEYS]
    return table.sort_values("volatility", ascending=False)


prices = pd.read_csv("fund_prices.csv")
print(risk_table(nav_returns(prices), 252).round(4).to_string())
