import numpy as np
import pandas as pd
from scipy import stats


def _check(confidence):
    if not 0 < confidence < 1:
        raise ValueError(f"confidence must be a decimal strictly between 0 and 1, not {confidence}")


def historical_var(returns, confidence):
    """Minus the (1 - confidence) quantile of the returns (linear interpolation): a positive loss."""
    _check(confidence)
    return float(-np.quantile(np.asarray(returns, dtype=float), 1 - confidence))


def parametric_var(returns, confidence, horizon=1, with_mean=False):
    """Normal VaR: z x sample sd x sqrt(horizon), less horizon x mean if asked."""
    _check(confidence)
    r = np.asarray(returns, dtype=float)
    var = stats.norm.ppf(confidence) * r.std(ddof=1) * np.sqrt(horizon)
    return float(var - horizon * r.mean()) if with_mean else float(var)


def horizon_returns(returns, horizon):
    """Overlapping compounded returns over `horizon` days, dated by each run's last day."""
    growth = (1 + returns).rolling(horizon).apply(np.prod, raw=True)
    return growth.iloc[horizon - 1:] - 1


def portfolio_returns(asset_returns, weights):
    """Constant-weight portfolio return, weights matched by name, on dates where every weighted asset has a return."""
    held = asset_returns[list(weights.index)].dropna()
    return held @ weights.to_numpy(dtype=float)


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
r = levels.pct_change().iloc[1:]
for c in (0.95, 0.99):
    print(f"index 1-day {c:.0%}: historical {historical_var(r, c):.4f}, parametric {parametric_var(r, c):.4f}")
month = horizon_returns(r, 21)
print(f"{len(month)} overlapping 21-day returns from {month.index[0].date()}; 95% VaR {historical_var(month, 0.95):.4f}")
