from datetime import date

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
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


def curve_shape(quotes):
    """("normal" | "flat" | "inverted", the 10Y minus 3M slope in basis points)."""
    slope = (quotes["10Y"] - quotes["3M"]) * 10_000
    shape = "normal" if slope > 25 else "inverted" if slope < -25 else "flat"
    return shape, slope


def quotes_on(curves, currency, day):
    rows = curves[(curves["currency"] == currency) & (curves["date"] == day)]
    return dict(zip(rows["tenor"], rows["yield"]))


def curve_summary(curves, day):
    """Shape, slope, two zero rates and the 5y5y forward for each currency's curve on `day`."""
    rows = {}
    for currency in ("USD", "GBP", "EUR", "ZAR"):
        quotes = quotes_on(curves, currency, day)
        curve = bootstrap_curve(quotes, currency)
        shape, slope = curve_shape(quotes)
        rows[currency] = {"slope_bp": slope, "shape": shape,
                          "zero_2y": -np.log(discount_factor(curve, 2.0)) / 2.0,
                          "zero_10y": -np.log(discount_factor(curve, 10.0)) / 10.0,
                          "forward_5y5y": forward_rate(curve, 5.0, 10.0)}
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "currency"
    return table


def rich_cheap(bonds, curves, settle):
    """Each government bond's market dirty price against its price off the curve, and the gap in yield."""
    built = {c: bootstrap_curve(quotes_on(curves, c, settle), c) for c in ("USD", "GBP", "EUR", "ZAR")}
    rows = {}
    for bond in bonds[bonds["kind"] == "government"].itertuples():
        args = (bond.coupon_rate, bond.coupons_per_year, bond.maturity_date, settle)
        market = bond.clean_price + accrued_interest(*args)
        model = curve_price(built[bond.currency], *args)
        solve = lambda price: brentq(lambda y: dirty_price(y, *args) - price, -0.5, 2.0, xtol=1e-15)
        rows[bond.bond_id] = {"currency": bond.currency, "market_dirty": market, "curve_dirty": model,
                              "yield_gap_bp": (solve(market) - solve(model)) * 10_000}
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "bond_id"
    return table


def spline_curve(quotes, currency):
    """bootstrap_curve with the par yields joined by a natural cubic spline instead of straight lines."""
    per_year, basis = FREQUENCY[currency], BASIS[currency]
    factors = {t: 1 / (1 + quotes[tenor] * t * 365 / basis) for tenor, t in (("3M", 0.25), ("6M", 0.5))}
    par = CubicSpline([1, 2, 5, 10, 30], [quotes[k] for k in ("1Y", "2Y", "5Y", "10Y", "30Y")], bc_type="natural")
    grid = [k / per_year for k in range(1, 30 * per_year + 1)]
    for n, t in enumerate(grid, start=1):
        if t < 1:
            continue
        coupon = float(par(t)) / per_year
        factors[t] = (1 - coupon * sum(factors[u] for u in grid[: n - 1])) / (1 + coupon)
    times = np.array(sorted(factors))
    dfs = np.array([factors[t] for t in times])
    return pd.DataFrame({"t": times, "discount_factor": dfs, "zero_rate": -np.log(dfs) / times})


curves = pd.read_csv("yield_curves.csv")
bonds = pd.read_csv("bonds.csv")
print(curve_summary(curves, "2023-12-29").round(4))
print(curve_summary(curves, "2026-10-30").round(4))
print(rich_cheap(bonds, curves, "2026-10-30").round(3))
usd = quotes_on(curves, "USD", "2026-10-30")
for name, curve in (("straight lines", bootstrap_curve(usd, "USD")), ("cubic spline", spline_curve(usd, "USD"))):
    jump = forward_rate(curve, 10, 10.5) - forward_rate(curve, 9.5, 10)
    print(f"{name}: six-month forward jump at 10 years {jump * 10_000:+.1f} bp")
