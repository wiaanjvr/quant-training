from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def months_before(day, months):
    """The ISO date `months` calendar months before `day`, on the same day of the month."""
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def days_between(start, end):
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def coupon_schedule(coupons_per_year, maturity, settle):
    """The coupon dates after `settle` (to maturity) and the coupon date before them."""
    step = 12 // coupons_per_year
    dates = [maturity]
    while months_before(dates[-1], step) > settle:
        dates.append(months_before(dates[-1], step))
    dates.reverse()
    return dates, months_before(dates[0], step)


def cash_flows(coupon_rate, coupons_per_year, maturity, settle):
    """Times in years, (w + k) / f, and payments per 100 of the coupons after `settle`."""
    dates, previous = coupon_schedule(coupons_per_year, maturity, settle)
    w = days_between(settle, dates[0]) / days_between(previous, dates[0])
    times = (w + np.arange(len(dates))) / coupons_per_year
    flows = np.full(len(dates), 100 * coupon_rate / coupons_per_year)
    flows[-1] += 100.0
    return times, flows


def days_30_360(start, end):
    """Days from start to end with every month counted as 30 days (US bond basis)."""
    first, second = date.fromisoformat(start), date.fromisoformat(end)
    d1 = min(first.day, 30)
    d2 = min(second.day, 30) if d1 == 30 else second.day
    return 360 * (second.year - first.year) + 30 * (second.month - first.month) + (d2 - d1)


def accrued_interest(coupon_rate, coupons_per_year, maturity, settle, convention="ACT/ACT"):
    """Coupon earned since the previous coupon date, per 100 of face value."""
    dates, previous = coupon_schedule(coupons_per_year, maturity, settle)
    coupon = 100 * coupon_rate / coupons_per_year
    if convention == "ACT/ACT":
        return coupon * days_between(previous, settle) / days_between(previous, dates[0])
    if convention == "30/360":
        return coupon * days_30_360(previous, settle) / (360 / coupons_per_year)
    if convention == "ACT/365":
        return 100 * coupon_rate * days_between(previous, settle) / 365
    raise ValueError(f"unknown day-count convention {convention!r}")


def dirty_price(ytm, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price per 100 at one yield (a float) or many (an array), compounded f times a year."""
    times, flows = cash_flows(coupon_rate, coupons_per_year, maturity, settle)
    y = np.asarray(ytm, dtype=float)
    prices = (flows * (1 + y[..., None] / coupons_per_year) ** (-coupons_per_year * times)).sum(axis=-1)
    return float(prices) if prices.ndim == 0 else prices


def clean_price(ytm, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price less ACT/ACT accrued interest."""
    return dirty_price(ytm, coupon_rate, coupons_per_year, maturity, settle) - accrued_interest(
        coupon_rate, coupons_per_year, maturity, settle)


def account_value(holdings, terms, settle, ytm=None):
    """The account's dirty value: at each bond's own clean price, or with every bond at the yield `ytm`."""
    total = 0.0
    for bond_id, face in holdings.items():
        bond = terms.loc[bond_id]
        args = (bond["coupon_rate"], int(bond["coupons_per_year"]), bond["maturity_date"], settle)
        price = bond["clean_price"] + accrued_interest(*args) if ytm is None else dirty_price(ytm, *args)
        total += face / 100 * price
    return total


def bond_yield(bond, settle):
    """One bond's yield to maturity from its clean price."""
    args = (bond["coupon_rate"], int(bond["coupons_per_year"]), bond["maturity_date"], settle)
    target = bond["clean_price"] + accrued_interest(*args)
    return brentq(lambda y: dirty_price(y, *args) - target, -0.9 * args[1], 10.0, xtol=1e-14)


def account_yield(holdings, bonds, settle):
    """The one yield at which every payment the account will receive is worth its dirty value today."""
    terms = bonds.set_index("bond_id").loc[list(holdings)]
    if terms["currency"].nunique() != 1 or terms["coupons_per_year"].nunique() != 1:
        raise ValueError("an account yield needs bonds in one currency with one coupon frequency")
    per_year = int(terms["coupons_per_year"].iloc[0])
    value = account_value(holdings, terms, settle)
    return brentq(lambda y: account_value(holdings, terms, settle, y) - value, -0.9 * per_year, 10.0, xtol=1e-14)


SETTLE = "2026-10-30"
bonds = pd.read_csv("bonds.csv")
accounts = pd.read_csv("bond_accounts.csv")
chen = accounts[accounts["client_id"] == "C022"]
holdings = dict(zip(chen["bond_id"], chen["face"]))

terms = bonds.set_index("bond_id")
values = {b: face / 100 * (terms.loc[b, "clean_price"] + accrued_interest(terms.loc[b, "coupon_rate"], int(terms.loc[b, "coupons_per_year"]),
                                                                          terms.loc[b, "maturity_date"], SETTLE)) for b, face in holdings.items()}
own = {b: bond_yield(terms.loc[b], SETTLE) for b in holdings}
average = sum(values[b] * own[b] for b in holdings) / sum(values.values())
whole = account_yield(holdings, bonds, SETTLE)

FINDINGS = {
    "account_yield": whole,
    "average_yield": average,
    "gap_bps": (average - whole) * 10_000,
    "letter_figure": "account yield",
    "caveat": "It is the account's return only if every bond is held to maturity, every payment is made and coupons are "
              "reinvested at the same rate; the B-rated bonds may not pay in full, and prices will move with yields meanwhile.",
}
print(FINDINGS)
