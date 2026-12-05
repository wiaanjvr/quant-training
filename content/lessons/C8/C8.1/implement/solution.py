"""The two numbers every research plan carries before the data is opened."""
import math

from scipy import stats


def _check_level(alpha, variations):
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between 0 and 1")
    if variations < 1:
        raise ValueError("a plan tries at least one variation")


def hurdle(variations, alpha=0.05):
    """The |t| one variation must exceed: two-sided, Bonferroni over `variations` tests at overall level `alpha`."""
    _check_level(alpha, variations)
    return float(stats.norm.ppf(1 - alpha / (2 * variations)))


def _multiplier(alpha, power, variations):
    if not 0 < power < 1:
        raise ValueError("power must be strictly between 0 and 1")
    return hurdle(variations, alpha) + stats.norm.ppf(power)


def required_months(ic, ic_sd, alpha=0.05, power=0.8, variations=1):
    """Months of monthly ICs needed to detect a true mean IC of `ic` with probability `power`."""
    if ic <= 0 or ic_sd <= 0:
        raise ValueError("ic and ic_sd must be positive")
    k = _multiplier(alpha, power, variations)
    return int(math.ceil((k * ic_sd / ic) ** 2))


def detectable_ic(months, ic_sd, alpha=0.05, power=0.8, variations=1):
    """The smallest true mean IC that `months` monthly observations detect with probability `power`."""
    if months <= 0 or ic_sd <= 0:
        raise ValueError("months and ic_sd must be positive")
    k = _multiplier(alpha, power, variations)
    return float(k * ic_sd / math.sqrt(months))


if __name__ == "__main__":
    print(f"Hurdle for 10 variations: {hurdle(10):.3f}")
    print(f"Months to detect an IC of 0.02: {required_months(0.02, 0.05, variations=10)}")
    print(f"Smallest detectable IC in 65 months: {detectable_ic(65, 0.05, variations=10):.4f}")
