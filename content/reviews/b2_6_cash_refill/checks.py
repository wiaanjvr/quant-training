import math

from scipy.optimize import minimize_scalar

from qcheck import check, expect


@check("annual_cost: fees plus missed return", concept="calc.objective_design",
       feedback="spending / q top-ups at `fee` each, plus `rate` on the average balance q / 2. Both terms are euros a year, "
       "so they can be added.")
def cost(s):
    expect.close(s.call("annual_cost", 40_000.0, 240_000.0, 150.0, 0.05), 150 * 6 + 0.05 * 20_000, kind="closed_form",
                 what="annual_cost(40_000, 240_000, 150, 0.05)")
    expect.close(s.call("annual_cost", 12_500.0, 90_000.0, 60.0, 0.04), 60 * 7.2 + 0.04 * 6_250, kind="closed_form",
                 what="annual_cost(12_500, 90_000, 60, 0.04)")


@check("cost_slope: the exact derivative", concept="calc.stationary_points",
       feedback="The derivative of fee * spending / q is -fee * spending / q^2, and of rate * q / 2 it is rate / 2.")
def slope(s):
    for q in (10_000.0, 37_947.0, 90_000.0):
        t = 1e-20
        want = ((150 * 240_000 / complex(q, t * q) + 0.05 * complex(q, t * q) / 2).imag) / (t * q)
        expect.close(s.call("cost_slope", q, 240_000.0, 150.0, 0.05), want, kind="closed_form", what=f"cost_slope({q:g}, 240_000, 150, 0.05)")


@check("best_top_up: the first-order condition, solved exactly", concept="calc.stationary_points",
       feedback="Set the slope to zero: fee * spending / q^2 = rate / 2, so q = sqrt(2 fee spending / rate). The second "
       "derivative, 2 fee spending / q^3, is positive, so this is the minimum. A bounded optimiser should agree.")
def best(s):
    for spending, fee, rate in ((240_000.0, 150.0, 0.05), (90_000.0, 60.0, 0.04), (240_000.0, 300.0, 0.05)):
        got = s.call("best_top_up", spending, fee, rate)
        res = minimize_scalar(lambda q: fee * spending / q + rate * q / 2, bounds=(1.0, 1e6), method="bounded",
                              options={"xatol": 1e-6})
        expect.close(got, math.sqrt(2 * fee * spending / rate), kind="closed_form", what=f"best_top_up({spending:g}, {fee:g}, {rate})")
        expect.close(got, res.x, rel=1e-5, what=f"best_top_up({spending:g}, {fee:g}, {rate}) against a bounded optimiser")
