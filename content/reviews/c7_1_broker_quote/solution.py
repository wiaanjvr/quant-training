from datetime import date

import numpy as np
from scipy.optimize import brentq


def months_before(day, months):
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def quoted_yield(clean_price, coupon_rate, coupons_per_year, maturity, settle):
    """The yield, compounded coupons_per_year times a year, that reproduces the clean price."""
    per_year, step = coupons_per_year, 12 // coupons_per_year
    dates = [maturity]
    while months_before(dates[-1], step) > settle:
        dates.append(months_before(dates[-1], step))
    dates.reverse()
    previous = months_before(dates[0], step)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days
    w = days(settle, dates[0]) / days(previous, dates[0])
    flows = np.full(len(dates), 100 * coupon_rate / per_year)
    flows[-1] += 100
    periods = w + np.arange(len(dates))
    target = clean_price + 100 * coupon_rate / per_year * (1 - w)
    return brentq(lambda y: (flows * (1 + y / per_year) ** -periods).sum() - target, -0.9 * per_year, 5.0, xtol=1e-14)


print(quoted_yield(96.40, 0.0425, 1, "2038-12-01", "2026-12-09"))
