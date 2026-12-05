# Part 2: The ladder and the bills. The reference code for part 1 is below; add liabilities_value, ladder_value and FINDINGS.
import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def bsm(kind, spot, strike, years, rate, vol, income):
    """Black-Scholes-Merton price and delta."""
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    carry, disc = math.exp(-income * years), math.exp(-rate * years)
    if kind == "call":
        return spot * carry * norm.cdf(d1) - strike * disc * norm.cdf(d2), carry * norm.cdf(d1)
    return strike * disc * norm.cdf(-d2) - spot * carry * norm.cdf(-d1), -carry * norm.cdf(-d1)


def smile_vol(quotes, spot, years, rate, income, strike):
    """Implied volatility at `strike`, straight lines between the quotes' own implied volatilities."""
    sheet = quotes.sort_values("strike")
    vols = [brentq(lambda v: bsm(k, spot, K, years, rate, v, income)[0] - p, 1e-6, 5.0, xtol=1e-14)
            for K, k, p in zip(sheet["strike"], sheet["kind"], sheet["price"])]
    strikes = sheet["strike"].to_numpy(dtype=float)
    if not strikes[0] <= strike <= strikes[-1]:
        raise ValueError(f"strike {strike} is outside the quoted range")
    return float(np.interp(strike, strikes, vols))


def collar_value(spot, years, rate, income, put_strike, put_vol, call_strike, call_vol):
    """One share, a bought put and a sold call, each at its own volatility."""
    return (spot + bsm("put", spot, put_strike, years, rate, put_vol, income)[0]
            - bsm("call", spot, call_strike, years, rate, call_vol, income)[0])
