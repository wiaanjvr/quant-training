def bond_price(coupon_rate, years, ytm, coupons_per_year=2, face=100.0):
    """Price on a coupon date: coupons and face value discounted at ytm, compounded coupons_per_year a year."""
    n = round(years * coupons_per_year)
    coupon = face * coupon_rate / coupons_per_year
    growth = 1 + ytm / coupons_per_year
    price = face / growth ** n
    for k in range(1, n + 1):
        price += coupon / growth ** k
    return price


def bond_yield(price, coupon_rate, years, coupons_per_year=2, face=100.0, tolerance=1e-10):
    """The yield between 0 and 1 at which bond_price equals price, by bisection."""
    low, high = 0.0, 1.0
    highest = bond_price(coupon_rate, years, low, coupons_per_year, face)
    lowest = bond_price(coupon_rate, years, high, coupons_per_year, face)
    if not lowest <= price <= highest:
        raise ValueError(f"no yield between 0% and 100% gives a price of {price}: the range is {lowest:.4f} to {highest:.4f}")
    while high - low > tolerance:
        mid = (low + high) / 2
        if bond_price(coupon_rate, years, mid, coupons_per_year, face) > price:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def price_change(coupon_rate, years, ytm, shift, coupons_per_year=2):
    """The change in price, as a decimal, when the yield moves from ytm to ytm + shift."""
    before = bond_price(coupon_rate, years, ytm, coupons_per_year)
    after = bond_price(coupon_rate, years, ytm + shift, coupons_per_year)
    return after / before - 1


print(bond_price(0.04, 10, 0.05))
print(bond_yield(92.21, 0.04, 10))
print(price_change(0.04, 30, 0.04, 0.01), price_change(0.04, 2, 0.04, 0.01))
