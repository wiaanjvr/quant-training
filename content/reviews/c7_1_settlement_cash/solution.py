from datetime import date


def months_before(day, months):
    start = date.fromisoformat(day)
    month, year = start.month - months, start.year
    while month < 1:
        month, year = month + 12, year - 1
    return date(year, month, start.day).isoformat()


def settlement_cash(face, clean_price, coupon_rate, coupons_per_year, maturity, settle):
    """Cash paid on settle: face / 100 times (clean price + ACT/ACT accrued interest per 100)."""
    step = 12 // coupons_per_year
    following = maturity
    while months_before(following, step) > settle:
        following = months_before(following, step)
    previous = months_before(following, step)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days
    accrued = 100 * coupon_rate / coupons_per_year * days(previous, settle) / days(previous, following)
    return face / 100 * (clean_price + accrued)


print(settlement_cash(400_000, 90.875, 0.025, 2, "2036-10-15", "2026-12-09"))
