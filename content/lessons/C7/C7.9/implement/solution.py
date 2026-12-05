import math

import pytest
from scipy.optimize import brentq
from scipy.stats import norm


def black_scholes(kind, spot, strike, years, rate, vol, income=0.0):
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * math.exp(-income * years) * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    if kind == "put":
        return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * math.exp(-income * years) * norm.cdf(-d1)
    raise ValueError(f"unknown option kind {kind!r}")


def no_arbitrage_bounds(kind, spot, strike, years, rate, income=0.0):
    """The range in which any model's price must lie: (lower, upper)."""
    share, cash = spot * math.exp(-income * years), strike * math.exp(-rate * years)
    if kind == "call":
        return max(share - cash, 0.0), share
    if kind == "put":
        return max(cash - share, 0.0), cash
    raise ValueError(f"unknown option kind {kind!r}")


def implied_vol(price, kind, spot, strike, years, rate, income=0.0):
    """The Black-Scholes volatility that reproduces `price`; ValueError for a price on or outside the bounds."""
    low, high = no_arbitrage_bounds(kind, spot, strike, years, rate, income)
    if not low < price < high:
        raise ValueError(f"a {kind} price of {price} is outside its no-arbitrage bounds ({low:.6g}, {high:.6g})")
    return brentq(lambda vol: black_scholes(kind, spot, strike, years, rate, vol, income) - price, 1e-6, 5.0,
                  xtol=1e-14, rtol=1e-14, maxiter=500)


def test_round_trip_for_puts_and_calls():
    for kind in ("put", "call"):
        for strike in (800.0, 1026.0, 1140.0, 1400.0):
            price = black_scholes(kind, 1139.57, strike, 364 / 365, 0.033952, 0.3055)
            assert abs(implied_vol(price, kind, 1139.57, strike, 364 / 365, 0.033952) - 0.3055) < 1e-7


def test_round_trip_with_income_and_high_volatility():
    price = black_scholes("put", 38.07, 32.0, 2.0, 0.025, 0.95, income=0.01)
    assert abs(implied_vol(price, "put", 38.07, 32.0, 2.0, 0.025, income=0.01) - 0.95) < 1e-7


def test_refuses_prices_outside_the_bounds():
    with pytest.raises(ValueError):
        implied_vol(1200.0, "call", 1139.57, 1140.0, 364 / 365, 0.033952)
    low, _ = no_arbitrage_bounds("put", 1139.57, 1400.0, 364 / 365, 0.033952)
    with pytest.raises(ValueError):
        implied_vol(low - 1.0, "put", 1139.57, 1400.0, 364 / 365, 0.033952)


print(f"90% index put: {implied_vol(68.37, 'put', 1139.57, 1026.0, 364 / 365, 0.033952):.4%}")
