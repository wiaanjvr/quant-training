import math

from qcheck import check, expect


def reference(value, adv, spread, vol, days, commission=3.0, y=0.5):
    """Day by day: each day sells value/days and pays its own rate."""
    total = 0.0
    for _ in range(days):
        q = value / days
        total += q * (commission + spread / 2 + 1e4 * y * vol * math.sqrt(q / adv)) / 1e4
    return total


@check("Selling USD 3m in one day", concept="qr.cost_models",
       feedback="Commission plus half the spread plus 10,000 x impact_coef x daily_vol x sqrt(Q / ADV), in bps of the "
       "value sold, times the value; with one day, Q is the whole sale.")
def one_day(s):
    s.expect_call("sale_cost", 3.0, 1.2, 35.0, 0.025, 1, returns=reference(3.0, 1.2, 35.0, 0.025, 1), tol=1e-12)


@check("Splitting the sale over five and twenty days", concept="qr.cost_models",
       feedback="Each day sells value / days, so each day's impact uses that smaller order; the fixed costs are paid on "
       "the whole value whatever the number of days.")
def split(s):
    for days in (5, 20):
        s.expect_call("sale_cost", 3.0, 1.2, 35.0, 0.025, days, returns=reference(3.0, 1.2, 35.0, 0.025, days), tol=1e-12)


@check("Another holding, with the commission and coefficient given", category="edge", concept="qr.slippage",
       feedback="Use every argument you are given: commission_bps and impact_coef change the rate.")
def other(s):
    s.expect_call("sale_cost", 12.0, 30.0, 6.0, 0.015, 3, commission_bps=1.0, impact_coef=1.0,
                  returns=reference(12.0, 30.0, 6.0, 0.015, 3, 1.0, 1.0), tol=1e-12)
