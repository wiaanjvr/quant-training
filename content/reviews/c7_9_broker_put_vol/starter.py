import math

from scipy.optimize import brentq
from scipy.stats import norm


def implied_vol(price, kind, spot, strike, years, rate):
    """The Black-Scholes volatility that gives `price`; ValueError outside the no-arbitrage bounds."""
    ...
