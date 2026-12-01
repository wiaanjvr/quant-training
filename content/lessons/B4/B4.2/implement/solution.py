import numpy as np
import pandas as pd


def sampling_distribution(population, statistic, n, trials, rng):
    """`trials` estimates of `statistic`, each from a sample of `n` values drawn with replacement from `population`.

    The samples are one (trials, n) array drawn from `rng`, a numpy Generator; `statistic` maps it to one
    estimate per row.
    """
    samples = rng.choice(np.asarray(population, dtype=float), size=(trials, n))
    return np.asarray(statistic(samples), dtype=float)


def estimator_report(estimates, truth):
    """Bias, standard error (ddof=1) and root mean squared error of a set of estimates of `truth`."""
    values = np.asarray(estimates, dtype=float)
    return {
        "bias": float(values.mean() - truth),
        "standard_error": float(values.std(ddof=1)),
        "rmse": float(np.sqrt(((values - truth) ** 2).mean())),
    }


levels = pd.read_csv("index.csv")["level"].to_numpy()
returns = levels[1:] / levels[:-1] - 1
rng = np.random.default_rng(20261201)

means = sampling_distribution(returns, lambda x: x.mean(axis=1), 21, 20_000, rng)
print("mean of 21 days:", estimator_report(means, returns.mean()), "sigma/sqrt(21):", returns.std() / np.sqrt(21))

for ddof in (0, 1):
    variances = sampling_distribution(returns, lambda x: x.var(axis=1, ddof=ddof), 5, 20_000, rng)
    report = estimator_report(variances, np.var(returns))
    print(f"variance of 5 days, ddof={ddof}: bias / population variance {report['bias'] / np.var(returns):+.3f}")

medians = sampling_distribution(returns, lambda x: np.median(x, axis=1), 21, 20_000, rng)
print("median of 21 days, against the mean:", estimator_report(medians, returns.mean()))
