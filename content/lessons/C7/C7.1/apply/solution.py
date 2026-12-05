from datetime import date, timedelta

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


# ---- The reconciliation ------------------------------------------------------------------------------

CAUSES = ["agrees", "accrued in price", "day count", "settlement date", "price"]


def next_business_day(day):
    """The next Monday-to-Friday date after `day` (no holidays in this calendar)."""
    following = date.fromisoformat(day) + timedelta(days=1)
    while following.weekday() >= 5:
        following += timedelta(days=1)
    return following.isoformat()


def diagnose(terms, clean, face, custodian, settle):
    """The cause of one position's difference, by the firm's rules, in order."""
    accrued = accrued_interest(*terms, settle)
    firm_value = face / 100 * (clean + accrued)
    if abs(custodian.market_value - firm_value) <= 0.05:
        return "agrees"
    if abs(custodian.clean_price - (clean + accrued)) <= 0.0006:
        return "accrued in price"
    if abs(custodian.clean_price - clean) <= 0.0006 and \
            abs(custodian.accrued - accrued_interest(*terms, settle, convention="30/360")) <= 1e-6:
        return "day count"
    later = next_business_day(settle)
    ytm = yield_to_maturity(clean, *terms, settle)
    if abs(custodian.clean_price - clean_price(ytm, *terms, later)) <= 0.0006 and \
            abs(custodian.accrued - accrued_interest(*terms, later)) <= 1e-6:
        return "settlement date"
    return "price"


def reconcile(bonds, custodian, settle):
    """The firm's and the custodian's value of every position, the difference and its cause."""
    terms = bonds.set_index("bond_id")
    rows = {}
    for position in custodian.itertuples():
        bond = terms.loc[position.bond_id]
        args = (bond["coupon_rate"], int(bond["coupons_per_year"]), bond["maturity_date"])
        firm_value = position.face / 100 * (bond["clean_price"] + accrued_interest(*args, settle))
        rows[position.bond_id] = {
            "currency": bond["currency"],
            "firm_value": firm_value,
            "custodian_value": position.market_value,
            "difference": position.market_value - firm_value,
            "cause": diagnose(args, bond["clean_price"], position.face, position, settle),
        }
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "bond_id"
    return table


def reconciliation_summary(table):
    """Total difference by cause (rows, in the firm's order) and currency (columns), zero where there is none."""
    summary = table.pivot_table(index="cause", columns="currency", values="difference", aggfunc="sum", fill_value=0.0)
    return summary.reindex(index=CAUSES, columns=["EUR", "GBP", "USD", "ZAR"], fill_value=0.0)


# ---- Tests: each would fail if the firm's own code made one of the custodian's mistakes ----------------

def test_act_act_differs_from_30_360():
    # 182 actual days of a 184-day period; 30/360 would give 179 / 180 of the coupon
    assert abs(accrued_interest(0.04875, 2, "2031-11-01", "2026-10-30") - 2.4375 * 182 / 184) < 1e-12


def test_accrued_counts_days_elapsed():
    # two days after the 1 November coupon a few hundredths have accrued, not almost a whole coupon
    assert abs(accrued_interest(0.075, 2, "2029-11-01", "2026-11-03") - 3.75 * 2 / 181) < 1e-12


def test_clean_price_excludes_accrued():
    dirty = dirty_price(0.05, 0.06, 2, "2030-04-15", "2026-10-30")
    accrued = accrued_interest(0.06, 2, "2030-04-15", "2026-10-30")
    assert accrued > 0.1
    assert abs(clean_price(0.05, 0.06, 2, "2030-04-15", "2026-10-30") - (dirty - accrued)) < 1e-12


def test_par_bond_on_a_coupon_date_yields_its_coupon():
    assert abs(yield_to_maturity(100.0, 0.04, 2, "2031-04-15", "2026-10-15") - 0.04) < 1e-10


bonds = pd.read_csv("bonds.csv")
custodian = pd.read_csv("custodian_bonds.csv")
table = reconcile(bonds, custodian, "2026-10-30")
print(table["cause"].value_counts())
print(reconciliation_summary(table).round(2))
