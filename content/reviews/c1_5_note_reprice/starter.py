FACE_HELD = 2_000_000.00  # USD face value of the Prescotts' 7-year 4.5% Treasury note


def holding_value(face_held, coupon_rate, years, ytm, coupons_per_year=2):
    """USD value of face_held of the note on a coupon date, at the yield ytm."""
    pass


def value_change(face_held, coupon_rate, years, old_ytm, new_ytm, coupons_per_year=2):
    """Change in the holding's USD value when the yield moves from old_ytm to new_ytm."""
    pass


print(value_change(FACE_HELD, 0.045, 7, 0.045, 0.0525), value_change(FACE_HELD, 0.045, 7, 0.045, 0.0375))
