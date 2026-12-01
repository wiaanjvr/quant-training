import math
import statistics


def nav_per_unit(assets, liabilities, units):
    """Net asset value per unit."""
    return (assets - liabilities) / units


def premium(market_price, nav):
    """Market price over NAV, minus one; None when there is no market price."""
    if market_price is None:
        return None
    return market_price / nav - 1


def value_after_charges(amount, gross_return, charge, years=30):
    """amount grown at gross_return a year, with the charge taken each year."""
    return amount * ((1 + gross_return) * (1 - charge)) ** years


def tracking(fund, index):
    """(difference, error): tracking difference and annualised tracking error."""
    difference = (fund[-1] / fund[0] - 1) - (index[-1] / index[0] - 1)
    daily = [(fund[t] / fund[t - 1] - 1) - (index[t] / index[t - 1] - 1) for t in range(1, len(fund))]
    return difference, statistics.stdev(daily) * math.sqrt(252)


print(nav_per_unit(512.6, 1.8, 8.6))
print(premium(1.2710, 1.3793), premium(None, 21.0826))
print(value_after_charges(1_000_000, 0.06, 0.001), value_after_charges(1_000_000, 0.06, 0.009))
print(tracking([100.0, 100.5, 100.3, 101.0], [1000.0, 1005.2, 1003.1, 1010.4]))
