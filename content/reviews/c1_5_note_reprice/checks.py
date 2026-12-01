import numpy as np

from qcheck import check, expect


def value(face, c, years, y, f=2):
    n = round(years * f)
    flows = np.full(n, 100 * c / f)
    flows[-1] += 100
    return face / 100 * float(flows @ (1 + y / f) ** -np.arange(1, n + 1))


@check("At a yield equal to the coupon, the note is worth its face value", concept="fin.bond_basics",
       feedback="Discount each coupon and the 100 at ytm / coupons_per_year per period; at a yield equal to the coupon the price is exactly 100.")
def par(s):
    s.expect_call("holding_value", 2_000_000.00, 0.045, 7, 0.045, returns=2_000_000.00, tol=0.005)


@check("A rise in yields costs money, a fall makes more", concept="fin.price_yield",
       feedback="Value the holding at both yields and subtract: the old value from the new.")
def moves(s):
    s.expect_call("value_change", 2_000_000.00, 0.045, 7, 0.045, 0.0525, returns=value(2e6, 0.045, 7, 0.0525) - value(2e6, 0.045, 7, 0.045), tol=0.005)
    s.expect_call("value_change", 2_000_000.00, 0.045, 7, 0.045, 0.0375, returns=value(2e6, 0.045, 7, 0.0375) - value(2e6, 0.045, 7, 0.045), tol=0.005)


@check("Annual coupons", category="edge", concept="fin.bond_basics",
       feedback="Use the coupon frequency you are given for both the number of periods and the rate per period.")
def annual(s):
    s.expect_call("holding_value", 500_000.00, 0.03, 5, 0.035, coupons_per_year=1, returns=value(5e5, 0.03, 5, 0.035, 1), tol=0.005)
