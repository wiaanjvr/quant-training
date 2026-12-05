import numpy as np
import pandas as pd
from scipy import stats


def kupiec(losses, var, level=0.99):
    """Breaches of a value at risk and Kupiec's likelihood-ratio test of their frequency."""
    losses = np.asarray(losses, dtype=float)
    n, breaches, p = len(losses), int((losses > var).sum()), 1 - level
    share = breaches / n
    log_null = (n - breaches) * np.log(1 - p) + breaches * np.log(p)
    log_fitted = (n - breaches) * np.log(1 - share) if breaches < n else 0.0
    log_fitted += breaches * np.log(share) if breaches else 0.0
    lr = -2 * (log_null - log_fitted)
    return {"breaches": breaches, "expected": n * p, "lr": float(lr), "p_value": float(stats.chi2.sf(lr, 1))}


level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = level.pct_change().dropna()
first, rest = returns.iloc[:261], returns.iloc[261:]
var = -(first.mean() + first.std(ddof=1) * stats.norm.ppf(0.01))
print(f"value at risk {var:.4f}:", kupiec(-rest.to_numpy(), var))
