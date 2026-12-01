import math


def horizon_sd(daily_sd, days):
    """Standard deviation over days trading days: variances of independent days add, so sd grows with sqrt(days)."""
    return daily_sd * math.sqrt(days)


def usd_sd(amount, usd_per_unit, return_sd):
    """Standard deviation, in USD, of amount x usd_per_unit x (1 + R): a constant times R, plus a constant."""
    return amount * usd_per_unit * return_sd


month = horizon_sd(0.0093, 21)
print(f"Month {month:.4f}, year {horizon_sd(0.0093, 252):.4f}; deposit USD {usd_sd(40_000_000, 0.0570, month):,.0f} a month")
