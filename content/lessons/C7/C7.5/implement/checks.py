import math

from qcheck import check, expect


@check("The cost of carry for an asset with no income", concept="deriv.forward_pricing",
       feedback="Buying the asset today with borrowed money and holding it to delivery costs S exp(r T): any other forward "
       "price lets someone lock in a profit with no risk.")
def no_income(s):
    s.expect_call("forward_price", 1888.28, 0.034, 1.0, returns=1888.28 * math.exp(0.034), tol=1e-9)
    s.expect_call("forward_price", 100.0, 0.05, 0.25, returns=100.0 * math.exp(0.0125), tol=1e-12)


@check("Income lowers the forward; storage raises it", concept="deriv.forward_pricing",
       feedback="The carry is the financing rate plus storage minus income: F = S exp((r + u - q) T). Income the holder "
       "receives is given up by the forward buyer, so it comes off; storage the holder pays comes on.")
def carry(s):
    s.expect_call("forward_price", 1139.57, 0.0335, 0.326, income=0.022, returns=1139.57 * math.exp((0.0335 - 0.022) * 0.326), tol=1e-9)
    s.expect_call("forward_price", 54.40, 0.0337, 0.575, storage=0.05, returns=54.40 * math.exp((0.0337 + 0.05) * 0.575), tol=1e-12)
    s.expect_call("forward_price", 80.0, 0.03, 2.0, income=0.05, storage=0.01, returns=80.0 * math.exp(-0.01 * 2.0), tol=1e-12)


@check("From a money-market rate to a continuous one", concept="calc.exp_log",
       feedback="A simple rate y over days on its basis grows money by 1 + y days / basis. The continuous rate over days / 365 "
       "years that grows it by the same factor is ln(1 + y days / basis) / (days / 365).")
def conversion(s):
    s.expect_call("continuous_rate", 0.06859, 182, 365, returns=math.log(1 + 0.06859 * 182 / 365) / (182 / 365), tol=1e-12)
    s.expect_call("continuous_rate", 0.03343, 182, 360, returns=math.log(1 + 0.03343 * 182 / 360) / (182 / 365), tol=1e-12)


@check("Covered interest parity for the rand", concept="deriv.fx_forwards",
       feedback="Spot is in rand per dollar, so the rand is the quote currency (ACT/365) and the dollar the base (ACT/360): "
       "F = S (1 + r_ZAR days / 365) / (1 + r_USD days / 360), as in C1.6.")
def cip(s):
    s.expect_call("fx_forward", 17.5294, 0.06859, 0.03343, 182, 365, 360,
                  returns=17.5294 * (1 + 0.06859 * 182 / 365) / (1 + 0.03343 * 182 / 360), tol=1e-10)


@check("The two forms of parity agree once the rates are converted", category="numerical", concept="deriv.fx_forwards",
       feedback="Treat the base currency's rate as the income of holding it: F = S exp((r_quote - r_base) T). With both rates "
       "converted by continuous_rate over the same days, it is exactly the simple-rate forward.")
def agree(s):
    simple = s.call("fx_forward", 1.2307, 0.03343, 0.03241, 273, 360, 365)
    carried = s.call("forward_price", 1.2307, s.call("continuous_rate", 0.03343, 273, 360), 273 / 365,
                     income=s.call("continuous_rate", 0.03241, 273, 365))
    expect.close(carried, simple, rel=1e-12, what="forward_price(..., income=continuous_rate(...)) against fx_forward(...)")


@check("A forward is worth nothing when struck and gains as the forward price rises", concept="deriv.forward_pricing",
       feedback="Long a forward struck at K: at delivery you gain F_T - K, so today it is worth (F_now - K) discounted from "
       "delivery at exp(-r T). A short position is worth the negative.")
def value(s):
    s.expect_call("forward_value", 17.8276, 17.8276, 0.067, 0.5, returns=0.0, tol=1e-12)
    s.expect_call("forward_value", 18.10, 17.8276, 0.067, 0.25, returns=(18.10 - 17.8276) * math.exp(-0.067 * 0.25), tol=1e-12)
    s.expect_call("forward_value", 18.10, 17.8276, 0.067, 0.25, long=False, returns=-(18.10 - 17.8276) * math.exp(-0.067 * 0.25), tol=1e-12)


@check("Basis is spot minus futures, and vanishes at expiry", category="edge", concept="deriv.futures_margining",
       feedback="The basis is spot minus futures (negative in contango, when futures sit above spot). On expiry the two "
       "prices are the same thing, so it is zero.")
def basis_sign(s):
    s.expect_call("basis", 17.5294, 17.6028, returns=17.5294 - 17.6028, tol=1e-12)
    s.expect_call("basis", 54.40, 54.40, returns=0.0, tol=1e-12)
