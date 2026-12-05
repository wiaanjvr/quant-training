# Part 2: Options. The reference code for part 1 is below; add option_rate, option_risk, option_shock and tests.
import numpy as np
import pandas as pd

from vh_curves import TENORS, bootstrap_curve, cash_flows, discount_factor, quotes_on


def _present_values(bond, quotes, settle, spread):
    times, flows = cash_flows(bond["coupon"], bond["frequency"], bond["maturity"], settle)
    curve = bootstrap_curve(quotes, bond["currency"])
    return times, flows * discount_factor(curve, times) * np.exp(-spread * times)


def bond_price(bond, quotes, settle, spread=0.0):
    """Dirty price per 100 off the curve built from `quotes`, with a continuously compounded spread."""
    return float(_present_values(bond, quotes, settle, spread)[1].sum())


def bond_risk(bond, quotes, settle, spread=0.0):
    """Price, duration and convexity to a parallel zero-curve shift, and C7.3's key-rate durations."""
    times, pv = _present_values(bond, quotes, settle, spread)
    price = pv.sum()
    krd = {}
    for tenor in TENORS:
        up = bond_price(bond, {**quotes, tenor: quotes[tenor] + 1e-4}, settle, spread)
        down = bond_price(bond, {**quotes, tenor: quotes[tenor] - 1e-4}, settle, spread)
        krd[tenor] = -(up - down) / (2 * price * 1e-4)
    return {"price": float(price), "duration": float((times * pv).sum() / price),
            "convexity": float((times**2 * pv).sum() / price), "krd": krd}


def bond_shock(bond, quotes, settle, shift, spread=0.0):
    """Change in dirty price for a parallel zero-curve shift: full revaluation, and duration with convexity."""
    risk = bond_risk(bond, quotes, settle, spread)
    full = bond_price(bond, quotes, settle, spread + shift) - risk["price"]
    estimate = risk["price"] * (-risk["duration"] * shift + 0.5 * risk["convexity"] * shift**2)
    return full, estimate
