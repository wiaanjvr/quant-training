import math

from scipy.stats import norm


def call_value(spot, strike, years, rate, vol):
    """Black-Scholes value of a European call on a share with no dividend."""
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    return spot * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)


print(round(call_value(114.59, 100.0, 1.5, 0.0347, 0.30), 2))
