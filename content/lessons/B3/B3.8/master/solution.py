import numpy as np
from scipy import stats


def wealth_after(gains, years, up, down):
    """Final wealth after `gains` good years out of `years`, starting from 1."""
    return (1 + up) ** gains * (1 + down) ** (years - gains)


def exact_outcomes(years, up, down, p):
    """Mean, median, chance of a loss and the median path's growth rate, from the binomial count of gains."""
    count = stats.binom(years, p)
    median = wealth_after(count.median(), years, up, down)
    losing = [k for k in range(years + 1) if wealth_after(k, years, up, down) < 1]
    return {
        "mean": (1 + p * up + (1 - p) * down) ** years,
        "median": float(median),
        "p_loss": float(sum(count.pmf(k) for k in losing)),
        "growth_rate": float(median ** (1 / years) - 1),
    }


def simulate_wealth(years, paths, up, down, p, rng):
    """Wealth paths starting at 1: each year multiplies by 1 + up with probability p, else by 1 + down."""
    factors = np.where(rng.random((paths, years)) < p, 1 + up, 1 + down)
    return np.hstack([np.ones((paths, 1)), np.cumprod(factors, axis=1)])


def simulated_outcomes(wealth):
    """The same figures from simulated paths, with the mean's Monte Carlo standard error."""
    final = np.asarray(wealth, dtype=float)[:, -1]
    years = np.asarray(wealth).shape[1] - 1
    median = float(np.median(final))
    return {
        "mean": float(final.mean()),
        "median": median,
        "p_loss": float((final < 1).mean()),
        "growth_rate": median ** (1 / years) - 1,
        "mean_se": float(final.std(ddof=1) / np.sqrt(len(final))),
    }


exact = exact_outcomes(20, 0.5, -0.4, 0.5)
simulated = simulated_outcomes(simulate_wealth(20, 200_000, 0.5, -0.4, 0.5, np.random.default_rng(20261201)))
for key in ("mean", "median", "p_loss", "growth_rate"):
    print(f"{key:>12}: exact {exact[key]:.4f}, simulated {simulated[key]:.4f}")
print(f"Standard error of the simulated mean: {simulated['mean_se']:.4f}")
