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


SETTLE = "2026-10-30"
QUOTES = quotes_on(pd.read_csv("yield_curves.csv"), "USD", SETTLE)
TREASURY = {"currency": "USD", "coupon": 0.03875, "frequency": 2, "maturity": "2034-04-15"}


def test_duration_is_the_slope_of_the_dirty_price():
    h = 1e-5
    price = bond_price(TREASURY, QUOTES, SETTLE)
    slope = (bond_price(TREASURY, QUOTES, SETTLE, h) - bond_price(TREASURY, QUOTES, SETTLE, -h)) / (2 * h)
    assert abs(bond_risk(TREASURY, QUOTES, SETTLE)["duration"] + slope / price) < 1e-6


def test_convexity_is_the_curvature_of_the_dirty_price():
    h = 1e-4
    price = bond_price(TREASURY, QUOTES, SETTLE)
    second = (bond_price(TREASURY, QUOTES, SETTLE, h) - 2 * price + bond_price(TREASURY, QUOTES, SETTLE, -h)) / h**2
    assert abs(bond_risk(TREASURY, QUOTES, SETTLE)["convexity"] - second / price) < 1e-4


def test_key_rate_durations_add_up_to_a_parallel_shift_of_the_quotes():
    price = bond_price(TREASURY, QUOTES, SETTLE)
    up = bond_price(TREASURY, {k: v + 1e-4 for k, v in QUOTES.items()}, SETTLE)
    down = bond_price(TREASURY, {k: v - 1e-4 for k, v in QUOTES.items()}, SETTLE)
    parallel = -(up - down) / (2 * price * 1e-4)
    assert abs(sum(bond_risk(TREASURY, QUOTES, SETTLE)["krd"].values()) - parallel) < 1e-6


risk = bond_risk(TREASURY, QUOTES, SETTLE)
print(f"price {risk['price']:.4f}, duration {risk['duration']:.4f}, convexity {risk['convexity']:.2f}")
print({k: round(v, 4) for k, v in risk["krd"].items()})
print("one point up: full {:.4f}, estimate {:.4f}".format(*bond_shock(TREASURY, QUOTES, SETTLE, 0.01)))
