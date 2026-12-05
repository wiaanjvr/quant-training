import math

import numpy as np

PAYOFFS = {
    "call": lambda spot, strike: np.maximum(spot - strike, 0.0),
    "put": lambda spot, strike: np.maximum(strike - spot, 0.0),
}


def payoff(kind, spot, strike):
    """Payoff at expiry of one long call or put, for a price or an array of prices."""
    if kind not in PAYOFFS:
        raise ValueError(f"unknown option kind {kind!r}: use 'call' or 'put'")
    result = PAYOFFS[kind](np.asarray(spot, dtype=float), strike)
    return float(result) if result.ndim == 0 else result


def leg_value(leg, spot):
    """One leg's value at expiry per unit held."""
    if leg["kind"] == "share":
        return np.asarray(spot, dtype=float)
    return payoff(leg["kind"], spot, leg["strike"])


def position_value(legs, spot):
    """Value at expiry of every leg times its quantity (negative for a short leg)."""
    total = sum(leg["quantity"] * leg_value(leg, spot) for leg in legs)
    return float(total) if np.ndim(total) == 0 else total


def position_profit(legs, spot):
    """Value at expiry less the premiums paid today (received for short legs); interest on premiums ignored."""
    return position_value(legs, spot) - sum(leg["quantity"] * leg["premium"] for leg in legs)


def parity_gap(call, put, spot, strike, rate, years, income=0.0):
    """C - P less what parity says it must be, S e^{-qT} - K e^{-rT}."""
    return call - put - (spot * math.exp(-income * years) - strike * math.exp(-rate * years))


def implied_forward(call, put, strike, rate, years):
    """The forward price a call and put with one strike imply: C - P = e^{-rT} (F - K)."""
    return strike + (call - put) * math.exp(rate * years)


collar = [{"kind": "share", "strike": None, "quantity": 1}, {"kind": "put", "strike": 32.0, "quantity": 1},
          {"kind": "call", "strike": 48.0, "quantity": -1}]
print("collar at 20, 40, 60:", position_value(collar, np.array([20.0, 40.0, 60.0])))
print("parity gap of the bank's 32 pair:", round(parity_gap(13.57, 6.68, 38.07, 32.0, 0.025135, 731 / 365), 4))
print("forward it implies:", round(implied_forward(13.57, 6.68, 32.0, 0.025135, 731 / 365), 4))
