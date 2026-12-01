"""Bond arithmetic from C1.5: coupon schedules and accrued interest (ACT/ACT within the coupon period)."""
from datetime import date


def months_before(day, months):
    """The ISO date `months` calendar months before day, on the same day of the month."""
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month += 12
        year -= 1
    return date(year, month, start.day).isoformat()


def days_between(start, end):
    """Calendar days from start to end."""
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def coupon_dates(maturity, settle, coupons_per_year):
    """ISO dates of the coupons still to be paid after settle, up to and including maturity, in order."""
    step = 12 // coupons_per_year
    dates = [maturity]
    while months_before(dates[-1], step) > settle:
        dates.append(months_before(dates[-1], step))
    return dates[::-1]


def accrued_interest(bond, settle):
    """Accrued interest per 100 of face value on settle, for a row from vh.market.bonds()."""
    per_year = bond["coupons_per_year"]
    dates = coupon_dates(bond["maturity_date"], settle, per_year)
    previous = months_before(dates[0], 12 // per_year)
    remaining = days_between(settle, dates[0]) / days_between(previous, dates[0])
    return 100 * bond["coupon_rate"] / per_year * (1 - remaining)
