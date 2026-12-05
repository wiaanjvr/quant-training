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


def yield_to_maturity(clean, coupon_rate, coupons_per_year, maturity, settle):
    """The yield at which the clean price is `clean` (C7.1), here by brentq on a wide bracket."""
    target = clean + accrued_interest(coupon_rate, coupons_per_year, maturity, settle)
    return brentq(lambda y: dirty_price(y, coupon_rate, coupons_per_year, maturity, settle) - target,
                  -0.9 * coupons_per_year, 10.0, xtol=1e-15)


def risk_measures(ytm, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price, Macaulay and modified duration (years), convexity (years squared) and DV01, per 100."""
    times, flows = cash_flows(coupon_rate, coupons_per_year, maturity, settle)
    growth = 1 + ytm / coupons_per_year
    pv = flows * growth ** (-coupons_per_year * times)
    dirty = pv.sum()
    macaulay = (times * pv).sum() / dirty
    modified = macaulay / growth
    convexity = (times * (times + 1 / coupons_per_year) * pv).sum() / dirty / growth**2
    return {"dirty": float(dirty), "macaulay": float(macaulay), "modified": float(modified),
            "convexity": float(convexity), "dv01": float(modified * dirty * 0.0001)}


def account_risk(accounts, bonds, settle, shift=0.01):
    """Each family's value, DV01, durations and the cost of a rise of `shift` in every yield, three ways."""
    terms = bonds.set_index("bond_id")
    rows = {}
    for client_id, holding in accounts.groupby("client_id", sort=False):
        value = dv01 = weighted_mod = weighted_conv = repriced = 0.0
        for position in holding.itertuples():
            bond = terms.loc[position.bond_id]
            args = (bond["coupon_rate"], int(bond["coupons_per_year"]), bond["maturity_date"], settle)
            ytm = yield_to_maturity(bond["clean_price"], *args)
            measures = risk_measures(ytm, *args)
            held = position.face / 100 * measures["dirty"]
            value += held
            dv01 += position.face / 100 * measures["dv01"]
            weighted_mod += held * measures["modified"]
            weighted_conv += held * measures["convexity"]
            repriced += position.face / 100 * (dirty_price(ytm + shift, *args) - measures["dirty"])
        modified, convexity = weighted_mod / value, weighted_conv / value
        rows[client_id] = {
            "client": holding["client"].iloc[0],
            "currency": holding["currency"].iloc[0],
            "value": value,
            "dv01": dv01,
            "modified_duration": modified,
            "convexity": convexity,
            "first_order": -modified * shift * value,
            "second_order": (-modified * shift + 0.5 * convexity * shift**2) * value,
            "repriced": repriced,
        }
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "client_id"
    return table


accounts = pd.read_csv("bond_accounts.csv")
bonds = pd.read_csv("bonds.csv")
risk = account_risk(accounts, bonds, "2026-10-30")
for client_id, row in risk.iterrows():
    print(f"{row['client']}: a one-point rise in every yield costs about {row['currency']} {-row['repriced']:,.0f} "
          f"({-row['repriced'] / row['value']:.1%}); DV01 {row['currency']} {row['dv01']:,.0f}")
