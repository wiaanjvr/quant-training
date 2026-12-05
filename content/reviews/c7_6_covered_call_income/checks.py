import numpy as np

from qcheck import check, expect

PRICES = np.array([0.0, 100.0, 132.57, 144.99, 145.0, 154.1, 170.0, 300.0])


@check("Profit at expiry across prices", concept="deriv.option_payoffs",
       feedback="Profit = (S_T - spot_now) + premium - max(S_T - strike, 0). Use np.maximum so that it works on an array.")
def profit(s):
    got = np.asarray(s.call("covered_call_profit", 132.57, 145.0, 9.10, PRICES), dtype=float)
    expect.seq_close(got, list(PRICES - 132.57 + 9.10 - np.maximum(PRICES - 145.0, 0)), tol=1e-9,
                     what="covered_call_profit(132.57, 145.0, 9.10, prices)")


@check("The profit is capped above the strike", concept="deriv.option_strategies",
       feedback="Above the strike the call takes every extra euro the share makes, so the profit stays at strike - spot_now + premium.")
def capped(s):
    got = np.asarray(s.call("covered_call_profit", 50.0, 55.0, 2.0, np.array([60.0, 90.0])), dtype=float)
    expect.seq_close(got, [7.0, 7.0], tol=1e-9, what="covered_call_profit(50.0, 55.0, 2.0, [60.0, 90.0])")


@check("Where the call starts to cost the family", category="edge", concept="deriv.option_strategies",
       feedback="Without the call the profit is S_T - spot_now; with it, the same plus the premium less the call's payoff. They "
       "are equal where the call pays exactly the premium: strike + premium.")
def regret(s):
    s.expect_call("regret_price", 145.0, 9.10, returns=154.10, tol=1e-9)
    s.expect_call("regret_price", 30.0, 0.0, returns=30.0, tol=1e-9)
