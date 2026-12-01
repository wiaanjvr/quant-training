import csv
from datetime import date

SETTLE = "2026-10-30"


def months_before(day, months):
    """The ISO date `months` calendar months before day, on the same day of the month.

    Every maturity in bonds.csv falls on the 1st or the 15th, so that day exists in every month."""
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month += 12
        year -= 1
    return date(year, month, start.day).isoformat()


def load_bonds(path):
    """The bond list as dicts; coupon_rate and clean_price as floats, coupons_per_year as an int."""
    pass


def coupon_dates(maturity, settle, coupons_per_year):
    """ISO dates of the coupons still to be paid after settle, up to and including maturity, in order."""
    pass


def accrued_interest(bond, settle):
    """Accrued interest per 100 on settle."""
    pass


def dirty_price(bond, ytm, settle):
    """Remaining cash flows per 100 discounted at ytm, compounded at the coupon frequency."""
    pass


def clean_price(bond, ytm, settle):
    """The dirty price less accrued interest."""
    pass


def yield_to_maturity(bond, settle, tolerance=1e-10):
    """The yield between 0 and 1 at which clean_price equals the bond's clean price, by bisection."""
    pass


bonds = load_bonds("bonds.csv") or []
for bond in bonds:
    if bond["issuer"] == "UK Government (gilt)":
        print(bond["bond_id"], bond["maturity_date"], yield_to_maturity(bond, SETTLE))
