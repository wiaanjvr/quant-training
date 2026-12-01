import numpy as np
import pandas as pd
from scipy import stats


def skill_interval(fund_returns, benchmark_returns, periods_per_year, level=0.95):
    """Two-sided t interval (low, high) for the annualised mean active return (fund minus benchmark).

    Exact coverage for independent, normally distributed active returns, at any record length of two periods
    or more; the period mean and both ends are annualised by multiplying by periods_per_year.
    """
    active = np.asarray(fund_returns, dtype=float) - np.asarray(benchmark_returns, dtype=float)
    n = len(active)
    half = stats.t.ppf(1 - (1 - level) / 2, n - 1) * active.std(ddof=1) / np.sqrt(n)
    return float((active.mean() - half) * periods_per_year), float((active.mean() + half) * periods_per_year)


record = pd.read_csv("thursley_record.csv")
thursley = skill_interval(record["fund_return"], record["benchmark_return"], 12)

prices = pd.read_csv("fund_prices.csv", parse_dates=["date"])
haef = prices[prices["fund_id"] == "HAEF"].set_index("date")["nav"].pct_change().dropna()
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
halberd = skill_interval(haef, index, 252)

FINDINGS = {
    "thursley_low": thursley[0],
    "thursley_high": thursley[1],
    "haef_low": halberd[0],
    "haef_high": halberd[1],
    "skill_shown": bool(thursley[0] > 0 or halberd[0] > 0),
    "limitations": "Both intervals assume independent returns and measure only sampling error over three years; they "
                   "are not forecasts, and a record chosen for a pitch is a selected sample.",
}
print(FINDINGS)
