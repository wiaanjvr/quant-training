from datetime import date


def settlement_cash(face, clean_price, coupon_rate, coupons_per_year, maturity, settle):
    """Cash paid on settle: face / 100 times (clean price + ACT/ACT accrued interest per 100)."""
    pass


print(settlement_cash(400_000, 90.875, 0.025, 2, "2036-10-15", "2026-12-09"))
