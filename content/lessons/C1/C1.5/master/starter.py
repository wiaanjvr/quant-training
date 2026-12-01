import csv
from datetime import date

SETTLE, END = "2026-10-30", "2027-10-29"
# The Sinclair Trust's gilt fund: bond id to face value held, GBP.
holdings = {"VHB019": 175_000, "VHB020": 300_000, "VHB021": 300_000, "VHB022": 225_000}

# ---- The firm's bond library (the reference solution of the Apply) --------------------------------


def months_before(day, months):
    """The ISO date `months` calendar months before day, on the same day of the month.

    Every maturity in bonds.csv falls on the 1st or the 15th, so that day exists in every month."""
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month += 12
        year -= 1
    return date(year, month, start.day).isoformat()


def days_between(start, end):
    """Calendar days from start to end."""
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def load_bonds(path):
    """The bond list as dicts; coupon_rate and clean_price as floats, coupons_per_year as an int."""
    with open(path, newline="", encoding="utf-8") as handle:
        bonds = []
        for row in csv.DictReader(handle):
            row["coupon_rate"] = float(row["coupon_rate"])
            row["coupons_per_year"] = int(row["coupons_per_year"])
            row["clean_price"] = float(row["clean_price"])
            bonds.append(row)
    return bonds


def coupon_dates(maturity, settle, coupons_per_year):
    """ISO dates of the coupons still to be paid after settle, up to and including maturity, in order."""
    step = 12 // coupons_per_year
    dates = [maturity]
    while months_before(dates[-1], step) > settle:
        dates.append(months_before(dates[-1], step))
    return dates[::-1]


def period_fraction(bond, settle):
    """(remaining coupon dates, w): w is the share of the current coupon period still to run."""
    per_year = bond["coupons_per_year"]
    dates = coupon_dates(bond["maturity_date"], settle, per_year)
    previous = months_before(dates[0], 12 // per_year)
    return dates, days_between(settle, dates[0]) / days_between(previous, dates[0])


def accrued_interest(bond, settle):
    """Accrued interest per 100 on settle."""
    _, w = period_fraction(bond, settle)
    return 100 * bond["coupon_rate"] / bond["coupons_per_year"] * (1 - w)


def dirty_price(bond, ytm, settle):
    """Remaining cash flows per 100 discounted at ytm, compounded at the coupon frequency."""
    per_year = bond["coupons_per_year"]
    dates, w = period_fraction(bond, settle)
    coupon = 100 * bond["coupon_rate"] / per_year
    price = 0.0
    for k in range(len(dates)):
        flow = coupon + (100 if k == len(dates) - 1 else 0)
        price += flow / (1 + ytm / per_year) ** (w + k)
    return price


def clean_price(bond, ytm, settle):
    """The dirty price less accrued interest."""
    return dirty_price(bond, ytm, settle) - accrued_interest(bond, settle)


def yield_to_maturity(bond, settle, tolerance=1e-10):
    """The yield between 0 and 1 at which clean_price equals the bond's clean price, by bisection."""
    target = bond["clean_price"]
    low, high = 0.0, 1.0
    if not clean_price(bond, high, settle) <= target <= clean_price(bond, low, settle):
        raise ValueError(f"no yield between 0% and 100% gives {bond['bond_id']} a clean price of {target}")
    while high - low > tolerance:
        mid = (low + high) / 2
        if clean_price(bond, mid, settle) > target:
            low = mid
        else:
            high = mid
    return (low + high) / 2


# ---- Your work -----------------------------------------------------------------------------------


def spread_table(bonds, settle):
    """One row per corporate bond: its yield, its same-currency benchmark and the spread in bps."""
    pass


def median_spreads(table):
    """Rating to the median spread in bps."""
    pass


def fund_return(holdings, bonds, settle, end, shift):
    """Start and end values, coupons, price return and total return of a holding of bonds."""
    pass


bonds = load_bonds("bonds.csv")
print(median_spreads(spread_table(bonds, SETTLE) or []))
print(fund_return(holdings, bonds, SETTLE, END, 0.015))
