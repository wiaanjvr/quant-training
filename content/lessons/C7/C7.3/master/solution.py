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



def curve_value(holdings, bonds, settle, quotes, currency):
    """The holdings' dirty value priced off the curve built from `quotes`."""
    curve = bootstrap_curve(quotes, currency)
    terms = bonds.set_index("bond_id")
    return sum(face / 100 * curve_price(curve, terms.loc[b, "coupon_rate"], int(terms.loc[b, "coupons_per_year"]),
                                        terms.loc[b, "maturity_date"], settle) for b, face in holdings.items())


def key_rate_durations(coupon_rate, coupons_per_year, maturity, settle, quotes, currency):
    """Sensitivity to each quote: bump it by +-1 bp, rebuild the curve, reprice."""
    price = curve_price(bootstrap_curve(quotes, currency), coupon_rate, coupons_per_year, maturity, settle)
    out = {}
    for tenor in quotes:
        up, down = dict(quotes), dict(quotes)
        up[tenor] += 0.0001
        down[tenor] -= 0.0001
        p_up = curve_price(bootstrap_curve(up, currency), coupon_rate, coupons_per_year, maturity, settle)
        p_down = curve_price(bootstrap_curve(down, currency), coupon_rate, coupons_per_year, maturity, settle)
        out[tenor] = -(p_up - p_down) / (2 * price * 0.0001)
    return out


def portfolio_change(holdings, bonds, settle, quotes, currency, shifts):
    """Proportional change in the holdings' curve value when each quote moves by shifts[tenor] (others unchanged)."""
    moved = {tenor: y + shifts.get(tenor, 0.0) for tenor, y in quotes.items()}
    return curve_value(holdings, bonds, settle, moved, currency) / curve_value(holdings, bonds, settle, quotes, currency) - 1


def portfolio_krds(holdings, bonds, settle, quotes, currency):
    """Value-weighted key-rate durations of the holdings."""
    terms = bonds.set_index("bond_id")
    curve = bootstrap_curve(quotes, currency)
    total, weighted = 0.0, {tenor: 0.0 for tenor in quotes}
    for bond_id, face in holdings.items():
        args = (terms.loc[bond_id, "coupon_rate"], int(terms.loc[bond_id, "coupons_per_year"]), terms.loc[bond_id, "maturity_date"], settle)
        value = face / 100 * curve_price(curve, *args)
        total += value
        for tenor, krd in key_rate_durations(*args, quotes, currency).items():
            weighted[tenor] += value * krd
    return {tenor: w / total for tenor, w in weighted.items()}


SETTLE = "2026-10-30"
curves = pd.read_csv("yield_curves.csv")
bonds = pd.read_csv("bonds.csv")
today = curves[(curves["date"] == SETTLE) & (curves["currency"] == "USD")]
march = curves[(curves["date"] == "2026-03-31") & (curves["currency"] == "USD")]
quotes, quotes_march = dict(zip(today["tenor"], today["yield"])), dict(zip(march["tenor"], march["yield"]))
bullet, barbell = {"VHB035": 2_000_000}, {"VHB033": 1_430_000, "VHB038": 555_000}
steepener = {"1Y": -0.0040, "2Y": -0.0040, "5Y": -0.0020, "30Y": 0.0060}

krd = {name: portfolio_krds(h, bonds, SETTLE, quotes, "USD") for name, h in (("bullet", bullet), ("barbell", barbell))}
steep = {name: portfolio_change(h, bonds, SETTLE, quotes, "USD", steepener) for name, h in (("bullet", bullet), ("barbell", barbell))}
since = {name: curve_value(h, bonds, SETTLE, quotes, "USD") / curve_value(h, bonds, SETTLE, quotes_march, "USD") - 1
         for name, h in (("bullet", bullet), ("barbell", barbell))}

FINDINGS = {
    "bullet_duration": sum(krd["bullet"].values()),
    "barbell_duration": sum(krd["barbell"].values()),
    "bullet_krd_30y": krd["bullet"]["30Y"],
    "barbell_krd_30y": krd["barbell"]["30Y"],
    "bullet_steepener": steep["bullet"],
    "barbell_steepener": steep["barbell"],
    "since_march_gap": since["barbell"] - since["bullet"],
    "explanation": "Both portfolios have the same total key-rate duration, but the barbell's sits at 2 and 30 years and the "
                   "bullet's at 5 and 10; a steepener raises the 30-year quote, which only the barbell owns. Since March the 2-year "
                   "quote rose 8 bp and the 30-year 42, and the barbell's two losses happened to add up to the bullet's.",
}
for name in ("bullet", "barbell"):
    print(name, {k: round(v, 3) for k, v in krd[name].items()}, f"steepener {steep[name]:+.2%}, since March {since[name]:+.2%}")
print(FINDINGS)
