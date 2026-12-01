import numpy as np
import pandas as pd


def normal_months(size, rng):
    return rng.normal(0.003, 0.02, size)


def smoothed_months(size, rng):
    phi = 0.4                       # each month carries 40% of the last month's surprise
    x = rng.normal(0.0, 0.02, size)
    for t in range(1, size[-1]):
        x[..., t] = phi * x[..., t - 1] + np.sqrt(1 - phi**2) * x[..., t]
    return 0.003 + x                # mean 0.003, standard deviation 0.02


def venture_multiples(size, rng):
    return 1 + rng.pareto(1.5, size)    # mean 3, infinite variance


def honest_share(draw, n, samples, mu, rng):
    """Share of simulated records whose average lies within 1.96 of its own standard errors of the true mean."""
    records = np.asarray(draw((samples, n), rng), dtype=float)
    means = records.mean(axis=1)
    errors = records.std(axis=1, ddof=1) / np.sqrt(n)
    return float((np.abs(means - mu) <= 1.96 * errors).mean())


def ar1_standard_error(x):
    """Standard error of the mean allowing for lag-one dependence: inflated by sqrt((1 + rho) / (1 - rho))."""
    x = pd.Series(np.asarray(x, dtype=float))
    rho = x.autocorr()
    return float(x.std(ddof=1) / np.sqrt(len(x)) * np.sqrt((1 + rho) / (1 - rho)))


def record_summary(x):
    """The record's average, its naive and dependence-adjusted standard errors, and the average in units of each."""
    values = np.asarray(x, dtype=float)
    mean = float(values.mean())
    naive = float(values.std(ddof=1) / np.sqrt(len(values)))
    adjusted = ar1_standard_error(values)
    return {"mean": mean, "naive_se": naive, "ar1_se": adjusted, "naive_ratio": mean / naive, "ar1_ratio": mean / adjusted}


rng = np.random.default_rng(20261201)
for name, draw, mu in (("normal", normal_months, 0.003), ("smoothed", smoothed_months, 0.003), ("venture", venture_multiples, 3.0)):
    print(f"{name}: honest error bars {honest_share(draw, 36, 20_000, mu, rng):.1%}")
record = pd.read_csv("oriel_record.csv")
summary = record_summary(record["fund_return"] - record["benchmark_return"])
print({k: round(v, 5) for k, v in summary.items()})
