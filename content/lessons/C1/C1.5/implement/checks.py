import numpy as np
from scipy.optimize import brentq

from qcheck import check, expect


def reference_price(c, years, y, f=2, face=100.0):
    """Vectorised: the cash-flow vector against the discount-factor vector."""
    n = round(years * f)
    flows = np.full(n, face * c / f)
    flows[-1] += face
    return float(flows @ (1 + y / f) ** -np.arange(1, n + 1))


def reference_yield(price, c, years, f=2, face=100.0):
    return brentq(lambda y: reference_price(c, years, y, f, face) - price, 0.0, 1.0, xtol=1e-15)


@check("A bond whose coupon equals its yield is worth par", concept="fin.bond_basics",
       feedback="Discount every coupon and the face value at y/f per period. When the coupon rate equals the yield, the sum is exactly the face value.")
def par(s):
    s.expect_call("bond_price", 0.04, 10, 0.04, returns=100.0, tol=1e-9)


@check("Discount and premium bonds", concept="fin.bond_basics",
       feedback="A coupon below the yield prices below par, a coupon above it prices above par. Each period's cash flow is discounted by (1 + y/f) raised to its period number.")
def discount_premium(s):
    s.expect_call("bond_price", 0.04, 10, 0.05, returns=reference_price(0.04, 10, 0.05), rel=1e-12)
    s.expect_call("bond_price", 0.06, 10, 0.04, returns=reference_price(0.06, 10, 0.04), rel=1e-12)


@check("Annual coupons, other face values and a zero coupon", category="edge", concept="fin.bond_basics",
       feedback="Use the coupon frequency you are given: EUR bonds pay once a year. The face value scales everything, and a zero-coupon bond is just the discounted face value.")
def variants(s):
    s.expect_call("bond_price", 0.03, 3, 0.04, coupons_per_year=1, returns=reference_price(0.03, 3, 0.04, 1), rel=1e-12)
    s.expect_call("bond_price", 0.05, 2.5, 0.045, face=1_000.0, returns=reference_price(0.05, 2.5, 0.045, 2, 1_000.0), rel=1e-12)
    s.expect_call("bond_price", 0.0, 10, 0.04, returns=100 / 1.02 ** 20, rel=1e-12)


@check("The yield is found from the price", concept="fin.price_yield",
       feedback="Bisect between 0 and 1: price at the midpoint, keep the half that still contains the target, and stop when the bracket is narrower than the tolerance.")
def yields(s):
    for price, c, years in [(92.21, 0.04, 10), (69.751, 0.015, 20), (104.5, 0.05, 7)]:
        actual = s.call("bond_yield", price, c, years)
        expect.close(actual, reference_yield(price, c, years), kind="numerical", what=f"bond_yield({price}, {c}, {years})")


@check("Price and yield round-trip", category="numerical", concept="fin.price_yield",
       feedback="bond_yield must undo bond_price: price a bond at a yield, then solve that price back to the same yield.")
def round_trip(s):
    for c, years, y, f in [(0.0325, 2, 0.0327, 2), (0.0375, 30.5, 0.0373, 2), (0.0475, 5, 0.0447, 1)]:
        price = reference_price(c, years, y, f)
        expect.close(s.call("bond_yield", price, c, years, coupons_per_year=f), y, kind="numerical", what=f"bond_yield(bond_price({c}, {years}, {y}, {f}), ...)")


@check("A price no yield in the bracket can give raises ValueError", category="edge", concept="fin.price_yield",
       feedback="Before searching, price the bond at both ends of the bracket. A target above the price at 0% or below the price at 100% has no answer there, and the search must say so instead of returning an edge.")
def impossible(s):
    expect.raises(ValueError, s.fn("bond_yield"), 250.0, 0.04, 10)
    expect.raises(ValueError, s.fn("bond_yield"), 0.5, 0.04, 10)


@check("Prices fall when yields rise, and long bonds fall further", concept="fin.price_yield",
       feedback="Reprice at ytm + shift and compare with the price at ytm. The longer the bond, the more of its value lies in distant cash flows, and the larger the change.")
def changes(s):
    for years in (2, 10, 30):
        expected = reference_price(0.04, years, 0.05) / reference_price(0.04, years, 0.04) - 1
        s.expect_call("price_change", 0.04, years, 0.04, 0.01, returns=expected, rel=1e-9)


@check("A fall in yields raises the price", category="edge", concept="fin.price_yield",
       feedback="A negative shift lowers the yield, so the change is positive; and it is larger than the fall for the same shift upwards.")
def fall(s):
    up = s.call("price_change", 0.015, 20, 0.0366, 0.01)
    down = s.call("price_change", 0.015, 20, 0.0366, -0.01)
    expect.close(down, reference_price(0.015, 20, 0.0266) / reference_price(0.015, 20, 0.0366) - 1, rel=1e-9, what="price_change(0.015, 20, 0.0366, -0.01)")
    expect.true(down > -up, f"A one-point fall should raise the price by more than a one-point rise lowers it: got {down:.4f} and {up:.4f}.")


@check("Hidden check", hidden=True, concept="fin.price_yield",
       feedback="Bisection must work for any frequency and face value, using them both in the price it compares with the target.")
def hidden(s):
    price = reference_price(0.08, 7, 0.0786, 1, 1_000.0)
    expect.close(s.call("bond_yield", price, 0.08, 7, coupons_per_year=1, face=1_000.0), 0.0786, kind="numerical", what="the yield of an annual bond with a face value of 1,000")
    zero = reference_price(0.0, 12, 0.0412)
    expect.close(s.call("bond_yield", zero, 0.0, 12), 0.0412, kind="numerical", what="the yield of a zero-coupon bond")
