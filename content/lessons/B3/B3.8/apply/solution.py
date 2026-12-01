import numpy as np


def note_payoffs(n, rng):
    """The Verity Cloud note's payoff per 100 for n lognormal price relatives."""
    r = np.exp(rng.normal(0.06, 0.30, n))
    return 11 + np.where(r >= 0.70, 100.0, 100 * r)


def venture_multiples(n, rng):
    """Pareto multiples with minimum 1 and tail index 1.5: mean 3, infinite variance."""
    return 1 + rng.pareto(1.5, n)


def mc_estimate(draw, n, rng):
    """(mean, standard error) from n draws: the law of large numbers and its sigma / sqrt(n) error."""
    x = np.asarray(draw(n, rng), dtype=float)
    return float(x.mean()), float(x.std(ddof=1) / np.sqrt(n))


def spread_by_size(draw, sizes, repeats, rng):
    """For each size, the interquartile range of repeated estimates of the mean."""
    spreads = []
    for n in sizes:
        means = [np.asarray(draw(n, rng), dtype=float).mean() for _ in range(repeats)]
        spreads.append(float(np.quantile(means, 0.75) - np.quantile(means, 0.25)))
    return spreads


def convergence_rate(sizes, spreads):
    """Slope of log(spread) on log(size): -0.5 for the square-root law."""
    return float(np.polyfit(np.log(sizes), np.log(spreads), 1)[0])


rng = np.random.default_rng(20261201)
sizes = [100, 400, 1600, 6400]
for name, draw in (("note payoff", note_payoffs), ("venture multiple", venture_multiples)):
    mean, se = mc_estimate(draw, 100_000, rng)
    rate = convergence_rate(sizes, spread_by_size(draw, sizes, 400, rng))
    print(f"{name}: {mean:.3f} (standard error {se:.3f}); convergence rate {rate:.2f}")
