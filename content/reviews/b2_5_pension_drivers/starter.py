import numpy as np

YEARS = 20


def real_pot(x):
    """Pension pot in today's GBP after YEARS years: contributions at each year end, growing with inflation,
    earning the annual return, deflated by inflation. x = [annual return, inflation, yearly contribution]."""
    annual_return, inflation, contribution = x
    k = np.arange(1, YEARS + 1)
    nominal = (contribution * (1 + inflation) ** (k - 1) * (1 + annual_return) ** (YEARS - k)).sum()
    return float(nominal / (1 + inflation) ** YEARS)


ASSUMPTIONS = np.array([0.055, 0.025, 12_000.0])
NAMES = ["annual return", "inflation", "contribution"]


def gradient(f, x, h):
    """Central differences with a relative step h, one input at a time."""
    ...


def elasticities(f, x, h):
    """Proportional change in f per proportional change in each input."""
    ...


def most_important(f, x, h, names):
    """Name of the input with the largest elasticity in absolute value."""
    ...
