"""Payment schedules for the firm's bond list, `bonds.csv`, so that a bond's price can be studied as a
function of its yield. Lesson C7 builds schedules like this one; here it is given.

Conventions (see the finance manifest): coupons are paid `coupons_per_year` times a year on the maturity
date's day of the month; accrued interest is ACT/ACT within the coupon period; prices are per 100 of face.
"""
import pandas as pd


def schedule(coupon_rate, coupons_per_year, maturity_date, price_date):
    """The remaining payments of one bond bought on `price_date`, as `(times, flows, accrued)`.

    - `times`: a NumPy array of the times to each payment, in years. A payment k coupon periods after the
      next coupon date is `(w + k) / m` years away, where `m` is `coupons_per_year` and `w` is the fraction of
      the current coupon period still to run, so `m * times` counts coupon periods.
    - `flows`: a NumPy array of the payments per 100 of face: the coupon `100 * coupon_rate / m` on each date,
      plus the 100 of face at maturity.
    - `accrued`: the interest earned since the last coupon date, per 100 of face. A buyer pays the clean price
      plus `accrued`.
    """
    m = int(coupons_per_year)
    step = pd.DateOffset(months=12 // m)
    maturity, settle = pd.Timestamp(maturity_date), pd.Timestamp(price_date)
    following = maturity
    while following - step > settle:
        following = following - step
    previous = following - step
    w = (following - settle).days / (following - previous).days
    dates = pd.date_range(following, maturity, freq=step) if following != maturity else pd.DatetimeIndex([maturity])
    count = len(dates)
    times = (w + pd.Series(range(count)).to_numpy()) / m
    coupon = 100 * coupon_rate / m
    flows = pd.Series([coupon] * count).to_numpy(dtype=float)
    flows[-1] += 100
    accrued = coupon * (1 - w)
    return times, flows, accrued
