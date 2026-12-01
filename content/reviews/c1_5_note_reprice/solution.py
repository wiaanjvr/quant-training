FACE_HELD = 2_000_000.00  # USD face value of the Prescotts' 7-year 4.5% Treasury note


def holding_value(face_held, coupon_rate, years, ytm, coupons_per_year=2):
    """USD value of face_held of the note on a coupon date, at the yield ytm."""
    n = round(years * coupons_per_year)
    coupon = 100 * coupon_rate / coupons_per_year
    growth = 1 + ytm / coupons_per_year
    price = sum(coupon / growth ** k for k in range(1, n + 1)) + 100 / growth ** n
    return face_held / 100 * price


def value_change(face_held, coupon_rate, years, old_ytm, new_ytm, coupons_per_year=2):
    """Change in the holding's USD value when the yield moves from old_ytm to new_ytm."""
    before = holding_value(face_held, coupon_rate, years, old_ytm, coupons_per_year)
    after = holding_value(face_held, coupon_rate, years, new_ytm, coupons_per_year)
    return after - before


print(value_change(FACE_HELD, 0.045, 7, 0.045, 0.0525), value_change(FACE_HELD, 0.045, 7, 0.045, 0.0375))
