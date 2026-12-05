from qcheck import check, expect


@check("Tonight's Greeks in desk units", concept="deriv.vega_theta_rho",
       feedback="Vega per point is vega / 100, theta per day theta / 365, rho per basis point rho / 10,000.")
def units(s):
    s.expect_call("desk_units", 182_400, -61_320, -95_000, returns=(1824.0, -61_320 / 365, -9.5), tol=1e-9)


@check("A move in all three", concept="deriv.vega_theta_rho",
       feedback="Add vega x points / 100, theta x days / 365 and rho x basis points / 10,000.")
def move(s):
    s.expect_call("move_estimate", 182_400, -61_320, -95_000, 2, 3, 10,
                  returns=182_400 * 0.02 - 61_320 * 3 / 365 - 95_000 * 0.001, tol=1e-9)


@check("Nothing moves, nothing changes", category="edge", concept="deriv.vega_theta_rho",
       feedback="With no move in volatility, time or rates the first-order change is zero.")
def still(s):
    s.expect_call("move_estimate", 182_400, -61_320, -95_000, 0, 0, 0, returns=0.0, tol=1e-12)
