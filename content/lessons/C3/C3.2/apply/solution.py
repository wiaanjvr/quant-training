import numpy as np
import pandas as pd
from scipy.optimize import brentq


def _schedule(coupons_per_year, settlement, maturity):
    """(previous coupon date, remaining coupon dates in order), stepping back from maturity."""
    settlement, maturity = pd.Timestamp(settlement), pd.Timestamp(maturity)
    step = 12 // coupons_per_year
    remaining, k = [], 0
    date = maturity
    while date > settlement:
        remaining.append(date)
        k += 1
        date = maturity - pd.DateOffset(months=step * k)
    return date, remaining[::-1]


def accrued_interest(coupon_rate, coupons_per_year, settlement, maturity):
    """Coupon earned since the previous coupon date, per 100 of face value (ACT/ACT)."""
    previous, remaining = _schedule(coupons_per_year, settlement, maturity)
    period_days = (remaining[0] - previous).days
    return 100 * coupon_rate / coupons_per_year * (pd.Timestamp(settlement) - previous).days / period_days


def dirty_price(quoted_yield, coupon_rate, coupons_per_year, settlement, maturity):
    """Present value per 100 of every remaining payment, at a yield compounded coupons_per_year times a year."""
    previous, remaining = _schedule(coupons_per_year, settlement, maturity)
    w = (remaining[0] - pd.Timestamp(settlement)).days / (remaining[0] - previous).days
    payments = np.full(len(remaining), 100 * coupon_rate / coupons_per_year)
    payments[-1] += 100
    periods = w + np.arange(len(remaining))
    return float((payments / (1 + quoted_yield / coupons_per_year) ** periods).sum())


def yield_to_maturity(clean_price, coupon_rate, coupons_per_year, settlement, maturity):
    """Quoted yield at which the dirty price equals clean price plus accrued interest."""
    target = clean_price + accrued_interest(coupon_rate, coupons_per_year, settlement, maturity)

    def error(y):
        return dirty_price(y, coupon_rate, coupons_per_year, settlement, maturity) - target

    low, high = -0.5, 1.0
    if error(low) * error(high) > 0:
        raise ValueError(f"no yield between {low} and {high} gives a clean price of {clean_price}")
    return brentq(error, low, high)


# Scratch area: Yarrow's two bonds and its after-tax cost of debt.
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
for bond_id in ["VHB063", "VHB064"]:
    b = bonds.loc[bond_id]
    f = int(b["coupons_per_year"])
    y = yield_to_maturity(b["clean_price"], b["coupon_rate"], f, b["price_date"], b["maturity_date"])
    effective = (1 + y / f) ** f - 1
    print(bond_id, "quoted", round(y, 6), "annual effective", round(effective, 6))
    if bond_id == "VHB063":
        print("Yarrow after-tax cost of debt:", round(effective * (1 - 0.2589), 6))
