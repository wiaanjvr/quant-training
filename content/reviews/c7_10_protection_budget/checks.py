from qcheck import check, expect


@check("The yearly cost", concept="deriv.hedge_cost",
       feedback="Premium over spot, divided by the years the put lasts: half a year's premium is doubled.")
def cost(s):
    s.expect_call("annual_cost", 2.95, 66.87, 0.5, returns=2.95 / 66.87 / 0.5, tol=1e-12)


@check("The fall that repays the premium", concept="deriv.hedge_cost",
       feedback="At expiry the put pays strike - price; it repays the premium when the price is strike - premium, a fall of "
       "1 - (strike - premium) / spot.")
def fall(s):
    s.expect_call("breakeven_fall", 66.87, 60.0, 2.95, returns=1 - (60.0 - 2.95) / 66.87, tol=1e-12)


@check("A free put at the money pays from the first cent", category="edge", concept="deriv.hedge_cost",
       feedback="With the strike at the spot and no premium, the breakeven fall is zero.")
def free(s):
    s.expect_call("breakeven_fall", 50.0, 50.0, 0.0, returns=0.0, tol=1e-12)
