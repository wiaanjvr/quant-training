import math

import numpy as np
from scipy.integrate import quad
from scipy.optimize import linprog

from qcheck import check, expect, short

FIELDS = {"cost": "number", "cost_per_point": "number", "taylor_3pct": "number", "resolved_3pct": "number",
          "house_price": "number", "pledge_price": "number", "income_price": "number",
          "dearest_commitment": ("house deposit", "pledge", "retirement income"),
          "cap_to_raise": tuple(f"year {t}" for t in range(10)), "plan_is_global": "bool", "assumption_risk": "text"}


def ref_commitments(r, house=600_000.0, pledge=400_000.0, income_extra=0.0):
    income = quad(lambda s: 40_000 * math.exp((0.025 - math.log1p(r)) * s), 0, 15, epsabs=1e-10, epsrel=1e-13)[0]
    return [(3, house), (6, pledge), (10, income + income_extra)]


def ref_lp(r, d, cap, comm=None):
    comm = comm or ref_commitments(r)
    A = np.array([[(1 + r) ** -t if t <= date else 0.0 for t in range(10)] for date, _ in comm])
    b = np.cumsum([amount * (1 + r) ** -date for date, amount in comm])
    res = linprog((1 + d) ** -np.arange(10.0), A_ub=-A, b_ub=-b, bounds=[(0, cap)] * 10, method="highs")
    return res.fun, -res.ineqlin.marginals, -res.upper.marginals


def ref_sensitivity(r, d, cap, h=1e-4):
    up, mid, down = ref_lp(r + h, d, cap)[0], ref_lp(r, d, cap)[0], ref_lp(r - h, d, cap)[0]
    return (up - down) / (2 * h), (up - 2 * mid + down) / h**2


def ref_prices(r, d, cap):
    mu = ref_lp(r, d, cap)[1]
    return np.array([(1 + r) ** -date * mu[j:].sum() for j, date in enumerate((3, 6, 10))])


@check(
    "least_cost and cost_sensitivity",
    concept="calc.taylor",
    feedback="Re-solve the whole plan at r + h, r and r - h. The first derivative is (up - down) / 2h and the second "
    "(up - 2 mid + down) / h^2. The second magnifies any error in the optimum by 1/h^2, which is why Part 2's plan must "
    "be exact rather than nearly so.",
)
def sensitivity(s):
    expect.close(s.call("least_cost", 0.04, 0.06, 200_000.0), ref_lp(0.04, 0.06, 200_000.0)[0], kind="numerical", what="least_cost(0.04, 0.06, 200000)")
    got = s.call("cost_sensitivity", 0.04, 0.06, 200_000.0, 1e-4)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`cost_sensitivity` should return (first, second), but it returned {short(got)}.")
    first, second = ref_sensitivity(0.04, 0.06, 200_000.0)
    expect.close(float(got[0]), first, rel=1e-6, what="cost_sensitivity(0.04, 0.06, 200000, 1e-4)[0]")
    expect.close(float(got[1]), second, rel=1e-3, what="cost_sensitivity(0.04, 0.06, 200000, 1e-4)[1]")


@check(
    "commitment_prices, confirmed by re-solving",
    concept="calc.lagrange_multipliers",
    feedback="Commitment j appears in every funding constraint from j on, discounted to today by (1 + r)^-tau_j, so its "
    "price is that factor times the sum of the funding multipliers from j on. Re-solving with EUR 1,000 more of a "
    "commitment raises the least cost by 1,000 times its price.",
)
def prices(s):
    got = np.asarray(s.call("commitment_prices", 0.04, 0.06, 200_000.0), dtype=float)
    expect.true(got.shape == (3,), f"`commitment_prices` should return three prices, but it returned {short(got)}.")
    base = ref_lp(0.04, 0.06, 200_000.0)[0]
    bumped = (ref_commitments(0.04, house=601_000.0), ref_commitments(0.04, pledge=401_000.0), ref_commitments(0.04, income_extra=1_000.0))
    for j, (name, comm) in enumerate(zip(("house deposit", "pledge", "retirement income"), bumped)):
        expect.close(float(got[j]), (ref_lp(0.04, 0.06, 200_000.0, comm)[0] - base) / 1_000, rel=1e-6, what=f"commitment_prices(...)[{j}] ({name})")


@check(
    "FINDINGS has exactly the keys the brief names",
    concept="calc.lagrange_multipliers",
    feedback="Build `FINDINGS` as a dict with the eleven keys in the brief: seven numbers, the two choices spelled exactly "
    "as listed, a True or False, and `assumption_risk` as a sentence or two of your own.",
)
def shape(s):
    s.findings(FIELDS)


@check(
    "Every figure in FINDINGS reproduces",
    concept="calc.taylor",
    feedback="The cost and the 3% cost from least_cost; cost_per_point as 0.01 times the first derivative with h = 0.0001; "
    "the Taylor estimate as V - 0.01 V' + 0.5 (0.01)^2 V''; the three prices from commitment_prices.",
)
def figures(s):
    found = s.findings(FIELDS)
    cost = ref_lp(0.04, 0.06, 200_000.0)[0]
    first, second = ref_sensitivity(0.04, 0.06, 200_000.0)
    expect.close(found["cost"], cost, kind="numerical", what='FINDINGS["cost"]')
    expect.close(found["cost_per_point"], 0.01 * first, rel=1e-6, what='FINDINGS["cost_per_point"]')
    expect.close(found["taylor_3pct"], cost - 0.01 * first + 0.5e-4 * second, rel=1e-5, what='FINDINGS["taylor_3pct"]')
    expect.close(found["resolved_3pct"], ref_lp(0.03, 0.06, 200_000.0)[0], kind="numerical", what='FINDINGS["resolved_3pct"]')
    for key, value in zip(("house_price", "pledge_price", "income_price"), ref_prices(0.04, 0.06, 200_000.0)):
        expect.close(found[key], float(value), rel=1e-6, what=f'FINDINGS["{key}"]')


@check(
    "The choices follow from the figures",
    concept="calc.convexity_tests",
    feedback="The dearest commitment is the one with the highest price per euro; the cap to raise is the year with the "
    "largest cap multiplier from Part 2. A linear objective with linear constraints is convex, so the KKT conditions prove "
    "a global optimum.",
)
def choices(s):
    found = s.findings(FIELDS)
    names = ("house deposit", "pledge", "retirement income")
    prices = [found["house_price"], found["pledge_price"], found["income_price"]]
    expect.equal(found["dearest_commitment"], names[int(np.argmax(prices))], what='FINDINGS["dearest_commitment"]')
    expect.equal(found["cap_to_raise"], f"year {int(np.argmax(ref_lp(0.04, 0.06, 200_000.0)[2]))}", what='FINDINGS["cap_to_raise"]')
    expect.true(found["plan_is_global"] is True or found["plan_is_global"] == True,
                'FINDINGS["plan_is_global"] is False, but the problem is convex and the plan satisfies the KKT conditions.')


@check(
    "The Taylor estimate is close to re-solving",
    category="numerical",
    concept="calc.taylor",
    feedback="At a one-point move the second-order estimate should be within a few hundred euros of the re-solved cost, a "
    "small fraction of the EUR 36,000 change. If it is far out, the second derivative was taken from an optimum that "
    "was not exact.",
)
def taylor_close(s):
    found = s.findings(FIELDS)
    expect.true(abs(found["taylor_3pct"] - found["resolved_3pct"]) < 500,
                f'FINDINGS["taylor_3pct"] is {found["taylor_3pct"]:,.2f} and FINDINGS["resolved_3pct"] {found["resolved_3pct"]:,.2f}.')


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.derivative",
    feedback="A hidden case measures the sensitivity at another assumed return. The function must re-solve at whatever "
    "return it is given, not reuse the 4% plan.",
)
def other_return(s):
    got = s.call("cost_sensitivity", 0.035, 0.06, 200_000.0, 1e-4)
    expect.close(float(got[0]), ref_sensitivity(0.035, 0.06, 200_000.0)[0], rel=1e-6, what="cost_sensitivity(another return)[0]")


@check(
    "Hidden check",
    hidden=True,
    concept="calc.lagrange_multipliers",
    feedback="A hidden case prices the commitments under a higher limit and another return, where different years are "
    "part-filled. Each price must come from that plan's own multipliers.",
)
def other_prices(s):
    got = np.asarray(s.call("commitment_prices", 0.05, 0.06, 250_000.0), dtype=float)
    want = ref_prices(0.05, 0.06, 250_000.0)
    for j in range(3):
        expect.close(float(got[j]), float(want[j]), rel=1e-6, what=f"commitment_prices(another case)[{j}]")
