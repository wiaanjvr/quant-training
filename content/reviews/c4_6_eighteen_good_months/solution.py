import math

from scipy import stats


def sharpe_interval(annual_sharpe, years, level=0.95):
    """Two-sided confidence interval for an annual Sharpe ratio from `years` of daily returns (Lo's standard error)."""
    se = math.sqrt((252 + annual_sharpe**2 / 2) / (252 * years))
    quantile = stats.norm.ppf(1 - (1 - level) / 2)
    return float(annual_sharpe - quantile * se), float(annual_sharpe + quantile * se)


print(sharpe_interval(1.2, 1.5))
