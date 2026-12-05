import numpy as np
import pandas as pd


def rolling_vol(returns, window):
    """Annualised sample volatility (ddof=1) of the `window` returns ending on each date; NaN until the window fills."""
    return returns.rolling(window).std() * np.sqrt(252)


def ewma_vol(returns, lam=0.94):
    """The firm's EWMA volatility: variance seeded with the first squared return, no mean, annualised."""
    if not 0 < lam < 1:
        raise ValueError(f"lam must be strictly between 0 and 1, not {lam}")
    variance = None
    out = []
    for r in returns.to_numpy(dtype=float):
        variance = r * r if variance is None else lam * variance + (1 - lam) * r * r
        out.append(np.sqrt(252 * variance))
    return pd.Series(out, index=returns.index)


def clustering(returns, max_lag=10):
    """Lag-k autocorrelations of returns and squared returns, and whether the squared ones lie outside the 95% band."""
    squared = returns ** 2
    band = 1.96 / np.sqrt(len(returns))
    lags = range(1, max_lag + 1)
    table = pd.DataFrame(
        {"returns": [returns.autocorr(k) for k in lags], "squared": [squared.autocorr(k) for k in lags]},
        index=pd.Index(lags, name="lag"),
    )
    table["squared_outside"] = table["squared"].abs() > band
    return table


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = levels.pct_change().iloc[1:]
print(pd.DataFrame({"rolling_63": rolling_vol(returns, 63), "ewma": ewma_vol(returns)}).loc["2025-10-10":"2025-10-14"])
print(clustering(returns, 3))
