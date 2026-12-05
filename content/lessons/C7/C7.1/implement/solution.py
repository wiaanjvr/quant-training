from datetime import date

import numpy as np
import pandas as pd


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


def newton_step(ytm, clean, coupon_rate, coupons_per_year, maturity, settle):
    """One step of Newton's method towards the yield at which the clean price is `clean`."""
    times, flows = cash_flows(coupon_rate, coupons_per_year, maturity, settle)
    growth = 1 + ytm / coupons_per_year
    discounted = flows * growth ** (-coupons_per_year * times)
    error = discounted.sum() - (clean + accrued_interest(coupon_rate, coupons_per_year, maturity, settle))
    slope = -(times * discounted).sum() / growth
    return float(ytm - error / slope)


def yield_to_maturity(clean, coupon_rate, coupons_per_year, maturity, settle):
    """The yield, compounded f times a year, at which the clean price is `clean`: Newton from the coupon."""
    if clean <= 0:
        raise ValueError(f"a clean price must be positive, not {clean}")
    y = coupon_rate
    for _ in range(50):
        following = newton_step(y, clean, coupon_rate, coupons_per_year, maturity, settle)
        if following <= -coupons_per_year:               # a step into the undefined region: go halfway instead
            following = (y - coupons_per_year) / 2
        if abs(following - y) < 1e-13:
            return following
        y = following
    raise ValueError("Newton's method did not converge in 50 steps")


def yield_table(bonds, settle):
    """Accrued interest, dirty price, yield and annual effective yield for every bond, indexed by bond_id."""
    rows = {}
    for bond in bonds.itertuples():
        args = (bond.coupon_rate, bond.coupons_per_year, bond.maturity_date, settle)
        accrued = accrued_interest(*args)
        ytm = yield_to_maturity(bond.clean_price, *args)
        rows[bond.bond_id] = {
            "accrued": accrued,
            "dirty": bond.clean_price + accrued,
            "ytm": ytm,
            "annual_effective": (1 + ytm / bond.coupons_per_year) ** bond.coupons_per_year - 1,
        }
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "bond_id"
    return table


bonds = pd.read_csv("bonds.csv")
table = yield_table(bonds, "2026-10-30")
print(table.round(6).head(8))
print("highest annual effective yield:", table["annual_effective"].idxmax(), round(table["annual_effective"].max(), 6))
