import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import linprog

from qcheck import check, expect, short


def ref_commitments(r):
    income = quad(lambda s: 40_000 * math.exp((0.025 - math.log1p(r)) * s), 0, 15, epsabs=1e-10, epsrel=1e-13)[0]
    return [(3, 600_000.0), (6, 400_000.0), (10, income)]


def ref_problem(r, n=10):
    comm = ref_commitments(r)
    A = np.array([[(1 + r) ** -t if t <= date else 0.0 for t in range(n)] for date, _ in comm])
    b = np.cumsum([amount * (1 + r) ** -date for date, amount in comm])
    return A, b


def ref_lp(r, d, cap):
    """HiGHS, independently: the optimum and its duals (marginals), in the sign convention of the brief."""
    A, b = ref_problem(r)
    cost = (1 + d) ** -np.arange(10.0)
    res = linprog(cost, A_ub=-A, b_ub=-b, bounds=[(0, cap)] * 10, method="highs")
    return res.x, res.fun, -res.ineqlin.marginals, -res.upper.marginals, res.lower.marginals


def plan_of(s, r, d, cap, label):
    got = s.call("cheapest_plan", r, d, cap)
    c = np.asarray(got, dtype=float) if isinstance(got, (list, tuple, np.ndarray)) else got
    expect.true(isinstance(c, np.ndarray) and c.shape == (10,), f"`{label}` should return ten contributions, but it returned {short(got)}.")
    A, b = ref_problem(r)
    expect.true(c.min() > -0.01 and c.max() < cap + 0.01, f"`{label}` breaks a limit: contributions run from {c.min():,.2f} to {c.max():,.2f}.")
    expect.true((A @ c - b).min() > -0.01, f"`{label}` overdraws the fund: the shortfall in today's money is {-(A @ c - b).min():,.2f}.")
    expect.close(float((c * (1 + d) ** -np.arange(10.0)).sum()), ref_lp(r, d, cap)[1], kind="numerical", what=f"the cost of {label}")
    return c


@check(
    "plan_cost: present value at the family's rate",
    concept="calc.objective_design",
    feedback="A contribution at t costs (1 + d)^-t today: the euro would otherwise have stayed in the business earning d. "
    "Add those up.",
)
def cost(s):
    c = np.array([0.0, 177_514.79, 200_000.0, 200_000.0, 0.0, 192_307.69, 200_000.0, 103_127.38, 200_000.0, 200_000.0])
    expect.close(s.call("plan_cost", c.copy(), 0.06), float((c * 1.06 ** -np.arange(10.0)).sum()), kind="closed_form", what="plan_cost(c, 0.06)")


@check(
    "cheapest_plan: the O'Riordans' plan",
    concept="calc.constrained_solvers",
    feedback="Minimise plan_cost subject to A @ c >= b from Part 1 and 0 <= c_t <= cap. The cost is checked to one part in "
    "a million, and every rule must hold to the cent.",
)
def plan(s):
    plan_of(s, 0.04, 0.06, 200_000.0, "cheapest_plan(0.04, 0.06, 200000)")


@check(
    "Your plan satisfies the KKT conditions",
    concept="calc.kkt",
    feedback="At the cheapest plan, the years strictly inside their limits pin down positive prices for the binding "
    "funding constraints; years at the limit must have a non-negative cap price, empty years a non-negative floor price.",
)
def kkt_signs(s):
    c = np.asarray(s.call("cheapest_plan", 0.04, 0.06, 200_000.0), dtype=float)
    A, b = ref_problem(0.04)
    cost = 1.06 ** -np.arange(10.0)
    capped, empty = c >= 200_000.0 - 0.01, c <= 0.01
    free, binding = ~capped & ~empty, A @ c - b <= 0.01
    mu = np.zeros(3)
    mu[binding] = np.linalg.lstsq(A[binding][:, free].T, cost[free], rcond=None)[0]
    pull = A.T @ mu
    expect.true((mu >= -1e-9).all() and (pull[capped] - cost[capped] >= -1e-9).all() and (cost[empty] - pull[empty] >= -1e-9).all(),
                "Your plan breaks a KKT sign condition, so a cheaper schedule exists.")


@check(
    "kkt_prices at the exact plan",
    concept="calc.lagrange_multipliers",
    feedback="Three binding funding constraints and three part-filled years: stationarity in those years fixes the three "
    "funding multipliers. Then each full year's cap price is the funding pull on it less its cost, and each empty year's "
    "floor price is its cost less the pull.",
)
def prices(s):
    x, _, mu, nu, eta = ref_lp(0.04, 0.06, 200_000.0)
    got = s.call("kkt_prices", x.copy(), 0.04, 0.06, 200_000.0)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`kkt_prices` should return (funding, caps, floors), but it returned {short(got)}.")
    for k, (name, want) in enumerate((("funding", mu), ("caps", nu), ("floors", eta))):
        values = np.asarray(got[k], dtype=float)
        expect.true(values.shape == want.shape, f"`kkt_prices(...)[{k}]` ({name}) should have shape {want.shape}, but it is {short(got[k])}.")
        for i in range(len(want)):
            expect.close(float(values[i]), float(want[i]), tol=1e-9, rel=1e-6, what=f"kkt_prices(...)[{k}][{i}] ({name})")


@check(
    "kkt_prices refuses an affordable plan that is not the cheapest",
    category="edge",
    concept="calc.kkt",
    feedback="Contributing the full limit every year keeps every promise, but no funding constraint binds, so every "
    "funding price is zero and nothing pulls on the full years: their cap prices would be negative. Raise ValueError.",
)
def refuses(s):
    expect.raises(ValueError, s.fn("kkt_prices"), np.full(10, 200_000.0), 0.04, 0.06, 200_000.0,
                  what="kkt_prices(the full limit every year, 0.04, 0.06, 200000)")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.objective_design",
    feedback="A hidden case makes the family's money cheaper than the fund's return. Then a euro contributed early costs "
    "less than one contributed late, and the cheapest plan moves to the start of the period. Nothing about the shape of "
    "the 6% plan may be assumed.",
)
def cheap_money(s):
    plan_of(s, 0.04, 0.025, 200_000.0, "the plan when the family's money is cheap")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.convexity_tests",
    feedback="A hidden case sets a limit so low that even contributing it every year cannot keep the promises. The "
    "feasible set is empty: raise ValueError rather than return a plan that overdraws the fund.",
)
def impossible(s):
    expect.raises(ValueError, s.fn("cheapest_plan"), 0.04, 0.06, 120_000.0, what="cheapest_plan(0.04, 0.06, a limit too low)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.constrained_solvers",
    feedback="A hidden case uses a higher limit and another return, so different years fill and the part-filled years move. "
    "The solver must find the optimum for whatever it is given.",
)
def other_limit(s):
    plan_of(s, 0.05, 0.06, 250_000.0, "the plan with another limit and return")
