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
    x = np.asarray(x, dtype=float)
    result = np.zeros(len(x))
    for i in range(len(x)):
        step = np.zeros(len(x))
        step[i] = h * x[i]
        result[i] = (f(x + step) - f(x - step)) / (2 * step[i])
    return result


def elasticities(f, x, h):
    """Proportional change in f per proportional change in each input: (df/dx_i) x_i / f."""
    x = np.asarray(x, dtype=float)
    return gradient(f, x, h) * x / f(x)


def most_important(f, x, h, names):
    """Name of the input with the largest elasticity in absolute value."""
    return names[int(np.argmax(np.abs(elasticities(f, x, h))))]


print(elasticities(real_pot, ASSUMPTIONS, 1e-6), most_important(real_pot, ASSUMPTIONS, 1e-6, NAMES))
