def bond_price(coupon_rate, years, ytm, coupons_per_year=2, face=100.0):
    """Price on a coupon date: coupons and face value discounted at ytm, compounded coupons_per_year a year."""
    pass


def bond_yield(price, coupon_rate, years, coupons_per_year=2, face=100.0, tolerance=1e-10):
    """The yield between 0 and 1 at which bond_price equals price, by bisection."""
    pass


def price_change(coupon_rate, years, ytm, shift, coupons_per_year=2):
    """The change in price, as a decimal, when the yield moves from ytm to ytm + shift."""
    pass


print(bond_price(0.04, 10, 0.05))
print(bond_yield(92.21, 0.04, 10))
print(price_change(0.04, 30, 0.04, 0.01), price_change(0.04, 2, 0.04, 0.01))
