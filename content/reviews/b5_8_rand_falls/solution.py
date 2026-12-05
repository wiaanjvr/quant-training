import numpy as np
import pandas as pd
from scipy import stats


def once_in(losses, years, q_threshold=0.95):
    """Peaks-over-threshold daily loss exceeded once in the given number of years of 252 trading days."""
    x = np.asarray(losses, dtype=float)
    threshold = np.quantile(x, q_threshold)
    y = x[x > threshold] - threshold
    xi, _, sigma = stats.genpareto.fit(y, floc=0)
    level = 1 - 1 / (252 * years)
    tail_ratio = len(x) / len(y) * (1 - level)
    if abs(xi) < 1e-12:
        return float(threshold - sigma * np.log(tail_ratio))
    return float(threshold + sigma / xi * (tail_ratio ** (-xi) - 1))


fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
rand_losses = -fx[fx["currency"] == "ZAR"].set_index("date")["usd_per_unit"].pct_change().dropna()
print(f"once-a-decade daily fall of the rand: {once_in(rand_losses, 10):.4f} (worst in the data {rand_losses.max():.4f})")
