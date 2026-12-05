import math

from scipy import stats


def months_to_decide(effect, monthly_sd, rules, alpha=0.05, power=0.8):
    """Months needed to detect a mean monthly difference of `effect` among `rules` Bonferroni-corrected tests."""
    hurdle = stats.norm.ppf(1 - alpha / (2 * rules))
    return int(math.ceil(((hurdle + stats.norm.ppf(power)) * monthly_sd / effect) ** 2))


print(months_to_decide(0.001, 0.004, 8))
