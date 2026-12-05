import math

from scipy.optimize import brentq
from scipy.stats import norm


def black_scholes(kind, spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def implied_vol(price, kind, spot, strike, years, rate):
    """The Black-Scholes volatility that gives `price`; ValueError outside the no-arbitrage bounds."""
    cash = strike * math.exp(-rate * years)
    low, high = (max(spot - cash, 0.0), spot) if kind == "call" else (max(cash - spot, 0.0), cash)
    if not low < price < high:
        raise ValueError(f"no volatility gives a {kind} price of {price}")
    return brentq(lambda v: black_scholes(kind, spot, strike, years, rate, v) - price, 1e-6, 5.0, xtol=1e-12)


print(f"{implied_vol(6.10, 'put', 132.57, 120.0, 1.0, 0.033953):.2%}")
