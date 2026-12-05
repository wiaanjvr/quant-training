# Explore: duration, convexity and the shortcut they give. Nothing here is graded.
from datetime import date

import numpy as np
import pandas as pd

bonds = pd.read_csv("bonds.csv").set_index("bond_id")


def months_before(day, months):
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def cash_flows(coupon_rate, per_year, maturity, settle):
    """Times in years (w + k) / f and payments per 100 after settle (C7.1's engine)."""
    dates = [maturity]
    while months_before(dates[-1], 12 // per_year) > settle:
        dates.append(months_before(dates[-1], 12 // per_year))
    dates.reverse()
    previous = months_before(dates[0], 12 // per_year)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days
    w = days(settle, dates[0]) / days(previous, dates[0])
    flows = np.full(len(dates), 100 * coupon_rate / per_year)
    flows[-1] += 100
    return (w + np.arange(len(dates))) / per_year, flows


def measures(times, flows, ytm, per_year):
    """Dirty price, Macaulay duration, modified duration and convexity, from the cash flows."""
    pv = flows * (1 + ytm / per_year) ** (-per_year * times)
    price = pv.sum()
    macaulay = (times * pv).sum() / price
    modified = macaulay / (1 + ytm / per_year)
    convexity = (times * (times + 1 / per_year) * pv).sum() / price / (1 + ytm / per_year) ** 2
    return price, macaulay, modified, convexity


settle = "2026-10-30"
shift = 0.01                                     # a rise of one percentage point in the yield
ladder = {"VHB017": 600_000, "VHB023": 400_000, "VHB027": 300_000, "VHB029": 250_000, "VHB018": 250_000}
yields = {"VHB017": 0.0326476173, "VHB023": 0.0492390530, "VHB027": 0.0633514397, "VHB029": 0.0800021689,
          "VHB018": 0.0345205968, "VHB021": 0.0366158232}

print(f"{'bond':7} {'value GBP':>12} {'Macaulay':>9} {'modified':>9} {'convexity':>10}")
values, modifieds = {}, {}
for bond_id, face in ladder.items():
    bond = bonds.loc[bond_id]
    times, flows = cash_flows(bond["coupon_rate"], 2, bond["maturity_date"], settle)
    price, mac, mod, conv = measures(times, flows, yields[bond_id], 2)
    values[bond_id], modifieds[bond_id] = face / 100 * price, mod
    print(f"{bond_id:7} {values[bond_id]:>12,.2f} {mac:>9.4f} {mod:>9.4f} {conv:>10.3f}")

gilt = bonds.loc["VHB021"]                        # the 1.5% gilt of 2046
times, flows = cash_flows(gilt["coupon_rate"], 2, gilt["maturity_date"], settle)
price, mac, mod, conv = measures(times, flows, yields["VHB021"], 2)
repriced = measures(times, flows, yields["VHB021"] + shift, 2)[0] / price - 1
print(f"\nVHB021 on {settle}: Macaulay {mac:.2f} years, modified {mod:.2f}, convexity {conv:.1f}")
print(f"yield +{shift:.2%}: repriced {repriced:+.2%}, duration {-mod * shift:+.2%}, "
      f"duration and convexity {-mod * shift + 0.5 * conv * shift ** 2:+.2%}")
