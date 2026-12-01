import math

from scipy import stats


def standard_error(sd, n):
    """Standard error of an average of n independent months: sd / sqrt(n)."""
    return sd / math.sqrt(n)


def luck_probability(mean, sd, n):
    """P(average >= mean) when the average is approximately N(0, sd^2 / n): no edge, the same volatility."""
    return float(stats.norm.sf(mean / standard_error(sd, n)))


print(f"Standard error {standard_error(0.012, 60):.5f}; luck matches the record with probability {luck_probability(0.0015, 0.012, 60):.3f}")
