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


curves = pd.read_csv("yield_curves.csv")
today = curves[(curves["date"] == "2026-10-30") & (curves["currency"] == "USD")]
usd = bootstrap_curve(dict(zip(today["tenor"], today["yield"])), "USD")
print(usd[usd["t"].isin([0.25, 0.5, 1, 2, 5, 10, 30])].round(6))
print("1y1y", round(forward_rate(usd, 1, 2), 6), "5y5y", round(forward_rate(usd, 5, 10), 6))
print("VHB035 off the curve:", round(curve_price(usd, 0.03875, 2, "2034-04-15", "2026-10-30"), 4))
