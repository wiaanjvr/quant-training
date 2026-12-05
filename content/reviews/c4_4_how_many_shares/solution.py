import math


def shares_needed(average_vol, average_corr, within):
    """Smallest number of equally weighted shares whose volatility is within `within` of the diversification limit."""
    variance = average_vol**2
    covariance = average_corr * variance
    target = (math.sqrt(covariance) + within) ** 2
    if variance <= target:
        return 1
    return max(1, math.ceil((variance - covariance) / (target - covariance) - 1e-12))


print(shares_needed(0.30, 0.20, 0.01))
