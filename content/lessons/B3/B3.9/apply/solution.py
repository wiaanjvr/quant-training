import numpy as np
from scipy import stats


def lottery_months(size, rng):
    """Small losses most months, occasional large gains: mean 0, standard deviation 0.02, skewness 2."""
    return rng.exponential(0.02, size) - 0.02


def crash_months(size, rng):
    """0.8% most months, a 15% loss in about one month in thirty."""
    return np.where(rng.random(size) < 0.03, -0.15, 0.008)


def two_point_moments(p, low, high):
    """Mean, standard deviation and skewness of a return that is low with probability p and high otherwise."""
    mean = p * low + (1 - p) * high
    var = p * (low - mean) ** 2 + (1 - p) * (high - mean) ** 2
    third = p * (low - mean) ** 3 + (1 - p) * (high - mean) ** 3
    return mean, var**0.5, third / var**1.5


def sample_means(draw, n, samples, rng):
    """samples averages of n draws each, from one (samples, n) draw."""
    return np.asarray(draw((samples, n), rng), dtype=float).mean(axis=1)


def clt_report(means, mu, sigma, n):
    """How the simulated averages compare with the normal approximation N(mu, sigma^2 / n)."""
    means = np.asarray(means, dtype=float)
    se = sigma / np.sqrt(n)
    return {
        "sd_ratio": float(means.std(ddof=1) / se),
        "skewness": float(stats.skew(means)),
        "below_2se": float((means <= mu - 2 * se).mean()),
        "above_2se": float((means >= mu + 2 * se).mean()),
    }


rng = np.random.default_rng(20261201)
crash_mu, crash_sd, crash_skew = two_point_moments(0.03, -0.15, 0.008)
for name, draw, mu, sigma, skew in (("lottery", lottery_months, 0.0, 0.02, 2.0),
                                    ("crash", crash_months, crash_mu, crash_sd, crash_skew)):
    report = clt_report(sample_means(draw, 36, 20_000, rng), mu, sigma, 36)
    print(f"{name}: " + ", ".join(f"{k} {v:.4f}" for k, v in report.items()) + f"; predicted skewness {skew / 6:.3f}")
