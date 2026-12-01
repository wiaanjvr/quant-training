import numpy as np
from scipy.optimize import minimize

from qcheck import check, expect, short

K = np.array([4e-7, 1e-7, 2.5e-7])


@check("cheapest_sales: equal marginal costs, adding up to the amount", concept="calc.lagrange_multipliers",
       feedback="At the cheapest plan every holding's marginal cost 2 k_i x_i is the same number, lambda; so x_i = lambda / "
       "(2 k_i), and the constraint sum x_i = amount gives lambda = 2 amount / sum(1 / k_i).")
def plan(s):
    for k, amount in ((K, 1_000_000.0), (np.array([1e-6, 3e-7]), 250_000.0)):
        got = s.call("cheapest_sales", k.copy(), amount)
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`cheapest_sales` should return (sales, multiplier), but it returned {short(got)}.")
        sales, lam = np.asarray(got[0], dtype=float), float(got[1])
        want_lam = 2 * amount / (1 / k).sum()
        expect.close(lam, want_lam, kind="closed_form", what=f"cheapest_sales(k, {amount:g})[1]")
        expect.close(float(sales.sum()), amount, kind="closed_form", what=f"cheapest_sales(k, {amount:g})[0].sum()")
        for i in range(len(k)):
            expect.close(float(sales[i]), want_lam / (2 * k[i]), kind="closed_form", what=f"cheapest_sales(k, {amount:g})[0][{i}]")


@check("The plan is cheaper than any other", concept="calc.lagrange_multipliers",
       feedback="An independent optimiser, with the same constraint, finds no cheaper plan. If yours costs more, the "
       "marginal costs at your answer are not equal.")
def cheapest(s):
    sales = np.asarray(s.call("cheapest_sales", K.copy(), 1_000_000.0)[0], dtype=float)
    scaled = K * 1e12                                    # sales in millions of euros: a well-scaled problem
    res = minimize(lambda y: (scaled * y**2).sum(), np.full(3, 1 / 3), jac=lambda y: 2 * scaled * y, method="SLSQP",
                   constraints=[{"type": "eq", "fun": lambda y: y.sum() - 1}], options={"ftol": 1e-15})
    expect.close(s.call("total_cost", sales, K.copy()), float((scaled * res.x**2).sum()), rel=1e-6, what="total_cost(your plan)")


@check("marginal_cost: the multiplier is the price of the next euro", concept="calc.lagrange_multipliers",
       feedback="Re-solve at amount + h and amount - h and take the central difference of the least total cost. It equals "
       "the multiplier, about 12 cents per euro for the Sorensens: the shadow price of the cash they need.")
def price(s):
    got = s.call("marginal_cost", K.copy(), 1_000_000.0, 100.0)
    expect.close(float(got), 2 * 1e6 / (1 / K).sum(), rel=1e-8, what="marginal_cost(K, 1_000_000, 100)")
