import numpy as np
import pandas as pd
from scipy import stats


def silverman_bandwidth(data):
    """0.9 min(sd, IQR / 1.34) n^(-1/5), with the sample standard deviation (ddof=1)."""
    x = np.asarray(data, dtype=float)
    iqr = np.quantile(x, 0.75) - np.quantile(x, 0.25)
    return float(0.9 * min(x.std(ddof=1), iqr / 1.34) * len(x) ** -0.2)


def kde_below(data, threshold, bandwidth):
    """The Gaussian KDE's probability of a value below the threshold: an average of normal cdfs."""
    x = np.asarray(data, dtype=float)
    return float(stats.norm.cdf((threshold - x) / bandwidth).mean())


fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
gbp = fx[fx["currency"] == "GBP"].set_index("date")["usd_per_unit"].pct_change().dropna()
bandwidth = silverman_bandwidth(gbp)
print(f"bandwidth {bandwidth:.5f}, P(GBP falls more than 1% in a day) = {kde_below(gbp, -0.01, bandwidth):.4f}")
