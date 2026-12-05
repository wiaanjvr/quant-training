import math


def fair_spread(hazard, recovery):
    """Annual spread that pays for default at rate hazard with the given recovery."""
    return hazard * (1 - recovery)


def default_by_year(hazard, years):
    """Probability, seen from today, of default during each of years 1, 2, ..., years."""
    return [math.exp(-hazard * (k - 1)) - math.exp(-hazard * k) for k in range(1, years + 1)]


print(fair_spread(0.03, 0.5), default_by_year(0.03, 5))
