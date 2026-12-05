import math

from scipy import stats


def review(returns, forecasts, confidence):
    """Exceedances, exact binomial and Kupiec p-values, and the mean loss on exceedance days."""
    hits = [r for r, v in zip(returns, forecasts) if r < -v]
    n, x, p = len(returns), len(hits), 1 - confidence

    def term(count, probability):
        return count * math.log(probability) if count > 0 else 0.0

    lr = -2 * (term(n - x, 1 - p) + term(x, p) - term(n - x, 1 - x / n) - term(x, x / n))
    return {"exceedances": x, "binomial_p": float(stats.binom.sf(x - 1, n, p)), "kupiec_p": float(stats.chi2.sf(lr, 1)),
            "mean_exceedance_loss": -sum(hits) / x if x else 0.0}
