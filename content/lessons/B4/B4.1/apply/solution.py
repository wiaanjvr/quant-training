import numpy as np
import pandas as pd

TRADING_DAYS = 252


def adviser_figures(values):
    """Each adviser's average return and risk, and the firm's definition, for a Series of daily values.

    Returns a DataFrame indexed by henrik, lerato, sophie and firm, with columns average_return and risk,
    all decimals. Standard deviations use ddof=1.
    """
    daily = values.pct_change().dropna()
    monthly = values.resample("ME").last().pct_change().dropna()
    n = len(daily)
    total = values.iloc[-1] / values.iloc[0] - 1
    volatility = daily.std() * np.sqrt(TRADING_DAYS)
    worst_fall = (1 - values / values.cummax()).max()
    rows = {
        "henrik": [daily.mean() * TRADING_DAYS, volatility],
        "lerato": [monthly.mean() * 12, monthly.std() * np.sqrt(12)],
        "sophie": [total / (n / TRADING_DAYS), worst_fall],
        "firm": [(1 + total) ** (TRADING_DAYS / n) - 1, volatility],
    }
    return pd.DataFrame.from_dict(rows, orient="index", columns=["average_return", "risk"])


def robust_volatility(values):
    """1.4826 times the median absolute deviation of daily returns, annualised on 252 days."""
    r = values.pct_change().dropna()
    mad = (r - r.median()).abs().median()
    return float(1.4826 * mad * np.sqrt(TRADING_DAYS))


growth = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)["growth"]
table = adviser_figures(growth)
print(table.round(4))
print(f"firm volatility / robust volatility: {table.loc['firm', 'risk'] / robust_volatility(growth):.2f}")
