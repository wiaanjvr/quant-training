import numpy as np
import pandas as pd
from scipy import stats

prices = pd.read_csv("prices.csv", parse_dates=["date"])
closes = prices.pivot(index="date", columns="ticker", values="close").sort_index()
jnf = closes["JNF"].pct_change().iloc[1:]


def tail_report(returns, threshold):
    """Observed bad days, each model's daily probability, and whether the observed count is plausible under it."""
    r = np.asarray(returns, dtype=float)
    days, observed = len(r), int((r <= threshold).sum())
    p_normal = float(stats.norm(r.mean(), r.std(ddof=1)).cdf(threshold))
    p_t = float(stats.t(*stats.t.fit(r)).cdf(threshold))
    at_least_normal = float(stats.binom(days, p_normal).sf(observed - 1))
    at_least_t = float(stats.binom(days, p_t).sf(observed - 1))
    return {
        "days": days,
        "observed": observed,
        "p_normal": p_normal,
        "p_t": p_t,
        "at_least_normal": at_least_normal,
        "at_least_t": at_least_t,
        "normal_plausible": at_least_normal >= 0.01,
        "t_plausible": at_least_t >= 0.01,
    }


def simulate_bad_years(returns, threshold, years, rng):
    """Bad days in each of `years` simulated years of 252 independent days from the fitted t."""
    df, loc, scale = stats.t.fit(np.asarray(returns, dtype=float))
    simulated = stats.t.rvs(df, loc, scale, size=(years, 252), random_state=rng)
    return (simulated <= threshold).sum(axis=1)


report = tail_report(jnf, -0.05)
for key, value in report.items():
    print(f"{key:>18}: {value}")
counts = simulate_bad_years(jnf, -0.05, 10_000, np.random.default_rng(20261201))
print(f"Simulated years with at least one day of -5% or worse: {(counts >= 1).mean():.1%}")
