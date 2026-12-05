# Explore: what a credit spread is paying for. Nothing here is graded.
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq

curves = pd.read_csv("yield_curves.csv")
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
SETTLE = "2026-10-30"


def months_before(day, months):
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def payments(bond, settle):
    """Times in years (w + k) / f, payments per 100, and the ACT/ACT accrued interest (C7.1)."""
    f = int(bond["coupons_per_year"])
    dates = [bond["maturity_date"]]
    while months_before(dates[-1], 12 // f) > settle:
        dates.append(months_before(dates[-1], 12 // f))
    dates.reverse()
    previous = months_before(dates[0], 12 // f)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days
    w = days(settle, dates[0]) / days(previous, dates[0])
    flows = np.full(len(dates), 100 * bond["coupon_rate"] / f)
    flows[-1] += 100
    return (w + np.arange(len(dates))) / f, flows, 100 * bond["coupon_rate"] / f * (1 - w)


def government_curve(currency, day):
    """C7.3's bootstrap: (times, discount factors) on the money-market points and the coupon grid."""
    rows = curves[(curves["date"] == day) & (curves["currency"] == currency)]
    q = dict(zip(rows["tenor"], rows["yield"]))
    f, basis = (1 if currency == "EUR" else 2), (360 if currency in ("USD", "EUR") else 365)
    factors = {t: 1 / (1 + q[k] * t * 365 / basis) for k, t in (("3M", 0.25), ("6M", 0.5))}
    grid = [k / f for k in range(1, 30 * f + 1)]
    for n, t in enumerate(grid, start=1):
        if t >= 1:
            c = float(np.interp(t, [1, 2, 5, 10, 30], [q[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")])) / f
            factors[t] = (1 - c * sum(factors[u] for u in grid[: n - 1])) / (1 + c)
    times = np.array([0.0] + sorted(factors))
    return times, np.log(np.array([1.0] + [factors[t] for t in sorted(factors)]))


bond_id = "VHB043"                  # Fenland Electric 6.125% 2033, dollars, rated BB
recovery = 0.40                     # share of face value recovered after a default

bond = bonds.loc[bond_id]
times, flows, accrued = payments(bond, SETTLE)
grid, log_dfs = government_curve(bond["currency"], SETTLE)
discount = np.exp(np.interp(times, grid, log_dfs))
dirty = bond["clean_price"] + accrued

spread = brentq(lambda s: (flows * discount * np.exp(-s * times)).sum() - dirty, -0.5, 2.0)
pv = flows * discount * np.exp(-spread * times)
hazard = spread / (1 - recovery)                       # the credit triangle
print(f"{bond_id} {bond['issuer']} ({bond['rating']}): dirty {dirty:.4f}, Z-spread {spread * 1e4:.1f} bp")
print(f"spread duration {(times * pv).sum() / pv.sum():.2f} years")
print(f"implied hazard {hazard:.4f} a year: default within 5 years {1 - np.exp(-5 * hazard):.1%}, "
      f"before maturity {1 - np.exp(-times[-1] * hazard):.1%}")
