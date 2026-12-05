# Explore: one bond across its coupon date, and Newton's method for a yield. Nothing here is graded.
from datetime import date

import numpy as np
import pandas as pd

bonds = pd.read_csv("bonds.csv").set_index("bond_id")


def months_before(day, months):
    """The ISO date `months` calendar months before `day`, on the same day of the month."""
    d = date.fromisoformat(day)
    month, year = d.month - months, d.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, d.day).isoformat()


def schedule(coupon_rate, per_year, maturity, settle):
    """Times in years (w + k) / f and cash flows per 100 of the payments after `settle`, and the accrued interest."""
    dates = [maturity]
    while months_before(dates[-1], 12 // per_year) > settle:
        dates.append(months_before(dates[-1], 12 // per_year))
    dates.reverse()
    previous = months_before(dates[0], 12 // per_year)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days
    w = days(settle, dates[0]) / days(previous, dates[0])
    times = (w + np.arange(len(dates))) / per_year
    flows = np.full(len(dates), 100 * coupon_rate / per_year)
    flows[-1] += 100
    return times, flows, 100 * coupon_rate / per_year * (1 - w)


def newton_yield(clean, coupon_rate, per_year, maturity, settle, start=None):
    """Yield from a clean price by Newton's method. Returns (yield, steps)."""
    times, flows, accrued = schedule(coupon_rate, per_year, maturity, settle)
    target = clean + accrued
    y = coupon_rate if start is None else start
    for steps in range(1, 100):
        discount = (1 + y / per_year) ** (-per_year * times)
        error = (flows * discount).sum() - target
        slope = -(times * flows * discount).sum() / (1 + y / per_year)
        y = y - error / slope
        if abs(error) < 1e-10:
            return y, steps
    raise ValueError("no convergence")


bond = bonds.loc["VHB029"]          # Lowther Offices 7.5% 2029, coupons on 1 May and 1 November
ytm = 0.080002                      # its yield on 30 October 2026
settle = "2026-10-30"

times, flows, accrued = schedule(bond["coupon_rate"], bond["coupons_per_year"], bond["maturity_date"], settle)
dirty = (flows * (1 + ytm / 2) ** (-2 * times)).sum()
print(f"settle {settle}: {len(flows)} payments, first in {times[0]:.4f} years")
print(f"dirty {dirty:.4f} = clean {dirty - accrued:.4f} + accrued {accrued:.4f}")

gilt = bonds.loc["VHB021"]          # the 1.5% gilt of 2046
found, steps = newton_yield(gilt["clean_price"], gilt["coupon_rate"], 2, gilt["maturity_date"], "2026-10-30")
print(f"VHB021: yield {found:.6f} in {steps} Newton steps from its coupon")
