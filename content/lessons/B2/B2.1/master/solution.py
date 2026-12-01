# Assessment: sixty-four bonds on one scale.
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from bond_schedule import schedule


def dirty_price(y, times, flows, m):
    """Price per 100 of face at yield y compounded m times a year: sum of flows times (1 + y/m)^(-m t)."""
    if y <= -m:
        raise ValueError(f"a yield of {y} is outside the domain y > {-m}")
    return float((np.asarray(flows) * (1 + y / m) ** (-m * np.asarray(times))).sum())


def yield_from_price(price, times, flows, m):
    """The yield at which dirty_price equals `price`, for any positive price a bond could trade at.

    The price is continuous and strictly decreasing in the yield, tends to infinity as y falls towards -m and
    to zero as y grows, so [-0.99 m, 1000] brackets the yield of every positive price met in practice."""
    if price <= 0:
        raise ValueError("a bond's price must be positive")
    low, high = -0.99 * m, 1_000.0
    return brentq(lambda y: dirty_price(y, times, flows, m) - price, low, high, xtol=1e-14)


def continuous_yield(y, m):
    """The continuously compounded rate equivalent to a yield compounded m times a year."""
    return m * np.log1p(y / m)


def bond_yields(bonds):
    """Each bond's yield at its own frequency and on the continuous scale, priced at clean plus accrued."""
    rows = []
    for bond in bonds.itertuples():
        frequency = int(bond.coupons_per_year)
        times, flows, accrued = schedule(bond.coupon_rate, frequency, bond.maturity_date, bond.price_date)
        bond_yield = yield_from_price(bond.clean_price + accrued, times, flows, frequency)
        rows.append({"bond_id": bond.bond_id, "currency": bond.currency, "yield": bond_yield,
                     "continuous_yield": continuous_yield(bond_yield, frequency)})
    return pd.DataFrame(rows).set_index("bond_id")


bonds = pd.read_csv("bonds.csv")
table = bond_yields(bonds)
government = table[bonds.set_index("bond_id")["kind"] == "government"]
print(government.sort_values("continuous_yield").groupby("currency").tail(1))
