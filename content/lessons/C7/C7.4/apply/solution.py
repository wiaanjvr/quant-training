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



TENORS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
FREQUENCY = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}


def bootstrap_curve(quotes, currency):
    """Discount factors and continuously compounded zero rates on the money-market points and the coupon grid."""
    per_year, basis = FREQUENCY[currency], BASIS[currency]
    factors = {t: 1 / (1 + quotes[tenor] * t * 365 / basis) for tenor, t in (("3M", 0.25), ("6M", 0.5))}
    par_times = [TENORS[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    par_yields = [quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")]
    grid = [k / per_year for k in range(1, 30 * per_year + 1)]
    for n, t in enumerate(grid, start=1):
        if t < 1:
            continue                                   # 0.5 for semi-annual currencies: the 6M money-market factor
        coupon = float(np.interp(t, par_times, par_yields)) / per_year
        earlier = sum(factors[u] for u in grid[: n - 1])
        factors[t] = (1 - coupon * earlier) / (1 + coupon)
    times = np.array(sorted(factors))
    dfs = np.array([factors[t] for t in times])
    return pd.DataFrame({"t": times, "discount_factor": dfs, "zero_rate": -np.log(dfs) / times})


def discount_factor(curve, t):
    """Discount factors at times t (years), log-linear between grid points, the last forward extended past 30 years."""
    times = np.concatenate([[0.0], curve["t"].to_numpy()])
    logs = np.concatenate([[0.0], np.log(curve["discount_factor"].to_numpy())])
    t = np.asarray(t, dtype=float)
    last_forward = (logs[-2] - logs[-1]) / (times[-1] - times[-2])
    result = np.exp(np.where(t <= times[-1], np.interp(t, times, logs), logs[-1] - last_forward * (t - times[-1])))
    return float(result) if result.ndim == 0 else result


def forward_rate(curve, t1, t2):
    """The continuously compounded forward rate from t1 to t2 years."""
    return float(np.log(discount_factor(curve, t1) / discount_factor(curve, t2)) / (t2 - t1))


def curve_price(curve, coupon_rate, coupons_per_year, maturity, settle):
    """Dirty price per 100: each payment discounted at the curve's factor for its time."""
    times, flows = cash_flows(coupon_rate, coupons_per_year, maturity, settle)
    return float((flows * discount_factor(curve, times)).sum())


def z_spread(dirty, times, flows, curve):
    """The continuously compounded spread s over the curve at which sum CF P(t) exp(-s t) equals the dirty price."""
    discounted = flows * discount_factor(curve, times)
    return brentq(lambda s: float((discounted * np.exp(-s * times)).sum()) - dirty, -0.5, 2.0, xtol=1e-15)


def spread_duration(times, flows, curve, spread):
    """-(1/P) dP/ds: the present-value-weighted average time of the payments at that spread, in years."""
    pv = flows * discount_factor(curve, times) * np.exp(-spread * times)
    return float((times * pv).sum() / pv.sum())


def hazard_from_spread(spread, recovery=0.4):
    """The credit triangle: the constant default intensity a spread pays for, given the recovery rate."""
    return spread / (1 - recovery)


def default_probability(hazard, years):
    """The probability of default within `years` at a constant hazard rate."""
    return 1 - np.exp(-hazard * years)


def risky_price(times, flows, curve, hazard, recovery=0.4):
    """Expected payments discounted on the curve: each paid if the issuer survives to its date, and recovery of
    `recovery` x 100 at the next payment date after a default."""
    discount = discount_factor(curve, times)
    survival = np.exp(-hazard * times)
    before = np.concatenate([[1.0], survival[:-1]])
    return float((flows * discount * survival).sum() + (recovery * 100 * discount * (before - survival)).sum())


RATINGS = ["A", "BBB", "BB", "B"]


def government_curves(curves, settle):
    """Each currency's government curve on `settle`."""
    built = {}
    for currency in ("USD", "GBP", "EUR", "ZAR"):
        rows = curves[(curves["currency"] == currency) & (curves["date"] == settle)]
        built[currency] = bootstrap_curve(dict(zip(rows["tenor"], rows["yield"])), currency)
    return built


def credit_table(bonds, curves, settle, recovery=0.4):
    """Z-spread, spread duration, spread DV01 per 100, triangle hazard and five-year default probability per corporate bond."""
    built = government_curves(curves, settle)
    rows = {}
    for bond in bonds[bonds["kind"] != "government"].itertuples():
        args = (bond.coupon_rate, bond.coupons_per_year, bond.maturity_date, settle)
        times, flows = cash_flows(*args)
        dirty = bond.clean_price + accrued_interest(*args)
        curve = built[bond.currency]
        spread = z_spread(dirty, times, flows, curve)
        duration = spread_duration(times, flows, curve, spread)
        hazard = hazard_from_spread(spread, recovery)
        rows[bond.bond_id] = {"currency": bond.currency, "rating": bond.rating, "z_spread_bp": spread * 10_000,
                              "spread_duration": duration, "spread_dv01": duration * dirty * 0.0001,
                              "hazard": hazard, "pd_5y": default_probability(hazard, 5)}
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "bond_id"
    return table


def rating_summary(table):
    """Count, median Z-spread and median hazard by rating, best rating first."""
    summary = table.groupby("rating").agg(bonds=("z_spread_bp", "size"), median_spread_bp=("z_spread_bp", "median"),
                                          median_hazard=("hazard", "median"))
    return summary.reindex([r for r in RATINGS if r in summary.index])


table = credit_table(pd.read_csv("bonds.csv"), pd.read_csv("yield_curves.csv"), "2026-10-30")
print(rating_summary(table).round(4))
print(table.loc[["VHB043", "VHB063"]].round(4))
