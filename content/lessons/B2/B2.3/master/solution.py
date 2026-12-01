# Assessment: the risk model speaks continuously.
import numpy as np
import pandas as pd

from bond_tools import bond_yield, schedule


def price(y, times, flows, m):
    return float((flows * (1 + y / m) ** (-m * times)).sum())


def continuous_sensitivities(y, times, flows, m):
    """dP/dy_c and d2P/dy_c2 at the bond's yield y, by the chain rule through y = m(e^(y_c/m) - 1)."""
    base = 1 + y / m                                         # dy/dy_c; and d2y/dy_c2 = base / m
    slope = float((-times * flows * base ** (-m * times - 1)).sum())                       # P'(y)
    curvature = float((times * (times + 1 / m) * flows * base ** (-m * times - 2)).sum())  # P''(y)
    first = slope * base
    second = curvature * base**2 + slope * base / m          # f''(g) g'^2 + f'(g) g''
    return first, second


def scenario_estimate(y, shift, times, flows, m):
    """Second-order Taylor estimate of the price change for a shift in the continuously compounded yield."""
    first, second = continuous_sensitivities(y, times, flows, m)
    return first * shift + 0.5 * second * shift**2


def scenario_repriced(y, shift, times, flows, m):
    """The same change from a full repricing at the shifted yield."""
    continuous = m * np.log1p(y / m)
    shifted = m * np.expm1((continuous + shift) / m)
    return price(shifted, times, flows, m) - price(y, times, flows, m)


def scenario_table(bonds, shift):
    """Estimated and repriced proportional price changes of every bond for a continuous-yield shift."""
    rows = []
    for bond in bonds.itertuples():
        frequency = int(bond.coupons_per_year)
        times, flows, accrued = schedule(bond.coupon_rate, frequency, bond.maturity_date, bond.price_date)
        dirty = bond.clean_price + accrued
        bond_rate = bond_yield(dirty, times, flows, frequency)
        value = price(bond_rate, times, flows, frequency)
        rows.append({"bond_id": bond.bond_id,
                     "estimate": scenario_estimate(bond_rate, shift, times, flows, frequency) / value,
                     "repriced": scenario_repriced(bond_rate, shift, times, flows, frequency) / value})
    return pd.DataFrame(rows).set_index("bond_id")


table = scenario_table(pd.read_csv("bonds.csv"), 0.005)
gap = (table["estimate"] - table["repriced"]).abs()
print(table.loc[gap.idxmax()], f"gap {gap.max():.2e}", sep="\n")
