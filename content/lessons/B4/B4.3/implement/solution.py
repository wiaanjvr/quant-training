import numpy as np
import pandas as pd
from scipy import stats


def mean_interval(x, level=0.95):
    """Two-sided t confidence interval (low, high) for the mean of the observations x, at `level`."""
    values = np.asarray(x, dtype=float)
    n = len(values)
    se = values.std(ddof=1) / np.sqrt(n)
    t = stats.t.ppf(1 - (1 - level) / 2, n - 1)
    mean = values.mean()
    return float(mean - t * se), float(mean + t * se)


def active_interval(fund, benchmark, periods_per_year, level=0.95):
    """Interval (low, high) for the annualised mean active return (fund minus benchmark, per period)."""
    active = np.asarray(fund, dtype=float) - np.asarray(benchmark, dtype=float)
    low, high = mean_interval(active, level)
    return low * periods_per_year, high * periods_per_year


record = pd.read_csv("thursley_record.csv")
low, high = active_interval(record["fund_return"], record["benchmark_return"], 12)
print(f"Thursley, annualised 95% interval for the mean active return: ({low:.4f}, {high:.4f})")
