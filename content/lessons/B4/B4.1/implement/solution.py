import numpy as np
import pandas as pd
from scipy import stats

TRADING_DAYS = 252


def return_summary(values):
    """The firm's fact-sheet statistics for one portfolio's daily values (a Series, oldest first).

    Returns a dict of floats: total and annualised returns as decimals, annualised volatility on 252 days,
    and the location, quantile and shape of the daily simple returns.
    """
    r = values.pct_change().dropna()
    n = len(r)
    total = values.iloc[-1] / values.iloc[0] - 1
    return {
        "since_launch": float(total),
        "annual_return": float((1 + total) ** (TRADING_DAYS / n) - 1),
        "arithmetic_annual": float(r.mean() * TRADING_DAYS),
        "annual_volatility": float(r.std() * np.sqrt(TRADING_DAYS)),  # pandas: ddof=1
        "median_daily": float(r.median()),
        "q05_daily": float(r.quantile(0.05)),                            # linear interpolation
        "skewness": float(stats.skew(r)),
        "excess_kurtosis": float(stats.kurtosis(r)),
    }


models = pd.read_csv("model_portfolios.csv", index_col="date", parse_dates=True)
for key, value in return_summary(models["balanced"]).items():
    print(f"{key:<18} {value: .6f}")
