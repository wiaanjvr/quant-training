import itertools

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(FUNDS)
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252


def random_inputs(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"F{i}" for i in range(n)]
    x = rng.normal(0, 0.01, (400, n)) + rng.normal(0, 0.006, (400, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    return pd.Series(rng.uniform(0.02, 0.10, n), index=names), cov


def closed_form(mu, cov, delta):
    """Independent route: w = w_GMV + (1/delta) Sigma^-1 (mu - (B/A) 1)."""
    S = cov.loc[mu.index, mu.index].to_numpy()
    m = mu.to_numpy()
    a, b = np.linalg.solve(S, np.ones(len(m))), np.linalg.solve(S, m)
    A, B = a.sum(), b.sum()
    return a / A + (b - B / A * a) / delta


def best_box(mu, cov, delta, cap):
    """Active-set enumeration: each asset at zero, at the cap or free; free assets solve the bordered system."""
    S = cov.loc[mu.index, mu.index].to_numpy()
    m = mu.to_numpy()
    n, best = len(m), None
    for state in itertools.product((0, 1, 2), repeat=n):
        free = [i for i in range(n) if state[i] == 1]
        w = np.array([cap if state[i] == 2 else 0.0 for i in range(n)])
        if free:
            k = len(free)
            K = np.block([[delta * S[np.ix_(free, free)], np.ones((k, 1))], [np.ones((1, k)), np.zeros((1, 1))]])
            rhs = np.r_[m[free] - delta * S[np.ix_(free, range(n))] @ w, 1 - w.sum()]
            try:
                w[free] = np.linalg.solve(K, rhs)[:k]
            except np.linalg.LinAlgError:
                continue
        if w.min() < -1e-10 or w.max() > cap + 1e-10 or abs(w.sum() - 1) > 1e-9:
            continue
        u = m @ w - delta / 2 * w @ S @ w
        if best is None or u > best[0]:
            best = (u, w)
    return best


def series(s, name, args, label, index):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.Series), f"`{name}({label})` should return a pandas Series, but it returned {short(got)}.")
    expect.true(list(got.index) == list(index), f"`{name}({label})` should be indexed {list(index)}; it is indexed {list(got.index)}.")
    return got.to_numpy(dtype=float)


def faulty_no_half(mu, cov, delta):
    return pd.Series(closed_form(mu, cov, 2 * delta), index=mu.index)


def faulty_no_budget(mu, cov, delta):
    S = cov.loc[mu.index, mu.index].to_numpy()
    return pd.Series(np.linalg.solve(delta * S, mu.to_numpy()), index=mu.index)


def reference_weights(mu, cov, delta):
    return pd.Series(closed_form(mu, cov, delta), index=mu.index)


@check("Utility of one portfolio", concept="opt.risk_aversion",
       feedback="U = mu'w - (delta / 2) w' Sigma w: the variance, not the volatility, and with the half.")
def one(s):
    w = pd.Series({"MWEI": 0.5, "HAEF": 0.0, "SGBE": 0.4, "KGLD": 0.1})
    v = w.to_numpy()
    expect.close(s.call("utility", w, MU, COV, 4.0), float(v @ MU.to_numpy() - 2.0 * v @ COV.to_numpy() @ v),
                 kind="numerical", what="utility(w, mu, cov, 4.0)")


@check("Utility of many portfolios, matched by label", category="edge", concept="la.quadratic_forms",
       feedback="For a DataFrame of portfolios return a Series indexed like its rows, each value mu'w - (delta / 2) w' Sigma w "
       "for that row. Select the columns in mu's order before multiplying; the frame's columns may come in another order.")
def many(s):
    rng = np.random.default_rng(20261201)
    W = pd.DataFrame(rng.dirichlet(np.ones(4), 50), columns=FUNDS, index=[f"p{i}" for i in range(50)])
    shuffled = W[["KGLD", "SGBE", "MWEI", "HAEF"]]
    got = s.call("utility", shuffled, MU, COV, 3.0)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(W.index),
                f"`utility(portfolios, mu, cov, 3.0)` should be a Series indexed like the portfolios' rows; it returned {short(got)}.")
    X = W.to_numpy()
    ref = X @ MU.to_numpy() - 1.5 * np.einsum("ij,jk,ik->i", X, COV.to_numpy(), X)
    expect.seq_close(got.to_numpy(dtype=float), list(ref), tol=1e-12, what="utility(portfolios, mu, cov, 3.0)")


@check("200,000 portfolios in well under a second", category="efficiency", concept="ds.numpy_vectorisation",
       feedback="Compute every w' Sigma w at once from the matrix of weights, for example ((W @ S) * W).sum(axis=1), "
       "instead of looping over the rows.")
def fast(s):
    rng = np.random.default_rng(20261202)
    W = pd.DataFrame(rng.dirichlet(np.ones(4), 200_000), columns=FUNDS)
    seconds = s.seconds("utility", W, MU, COV, 4.0)
    expect.true(seconds < 1.0, f"`utility` took {seconds:.2f} s for 200,000 portfolios; a vectorised version takes a few hundredths.")


@check("The budget-only optimum", concept="calc.gradient",
       feedback="Solve [[delta Sigma, 1], [1', 0]] [w, eta] = [mu, 1]: the gradient mu - delta Sigma w is equal across "
       "assets, and the weights sum to one. Match cov to mu by label first.")
def optimum(s):
    for delta in (2.0, 4.0, 8.0):
        w = series(s, "utility_weights", (MU, COV, delta), f"mu, cov, {delta}", MU.index)
        expect.seq_close(w, list(closed_form(MU, COV, delta)), tol=1e-9, what=f"utility_weights(mu, cov, {delta})")
    shuffled = COV.loc[FUNDS[::-1], FUNDS[::-1]]
    w = series(s, "utility_weights", (MU, shuffled, 4.0), "mu, cov_in_another_order, 4.0", MU.index)
    expect.seq_close(w, list(closed_form(MU, COV, 4.0)), tol=1e-9, what="utility_weights(mu, cov_in_another_order, 4.0)")


@check("Risk aversion from a target return, and back", concept="opt.risk_aversion",
       feedback="The budget-only optimum's return is B/A + D / (A delta), so delta = D / (A (m - B/A)). A target at or "
       "below B/A, the minimum-variance return, has no positive delta: raise ValueError.")
def implied(s):
    mu, cov = random_inputs(5, 20261203)
    for delta in (1.5, 6.0):
        m = float(closed_form(mu, cov, delta) @ mu.to_numpy())
        expect.close(s.call("implied_risk_aversion", mu, cov, m), delta, kind="numerical",
                     what=f"implied_risk_aversion(mu, cov, {m:.6f})")
    S = cov.to_numpy()
    a, b = np.linalg.solve(S, np.ones(5)), np.linalg.solve(S, mu.to_numpy())
    expect.raises(ValueError, s.fn("implied_risk_aversion"), mu, cov, float(b.sum() / a.sum()) - 0.001,
                  what="implied_risk_aversion(mu, cov, a target below B/A)")


@check("The bounded problem: the funds at three risk aversions", concept="opt.quadratic_programming",
       feedback="Weights must sum to one, lie between 0 and the cap (to 1e-6) and leave no allowed portfolio with a higher "
       "utility (by more than 1e-7). Tighten your solver's tolerance and check the answer, not the status.")
def bounded(s):
    for delta in (2.0, 4.0, 8.0):
        w = series(s, "long_only_utility", (MU, COV, delta, 0.6), f"mu, cov, {delta}, cap=0.6", MU.index)
        best = best_box(MU, COV, delta, 0.6)
        expect.true(w.min() >= -1e-6 and w.max() <= 0.6 + 1e-6 and abs(w.sum() - 1) <= 1e-6,
                    f"`long_only_utility(mu, cov, {delta}, 0.6)` gives {np.round(w, 6).tolist()}, which breaks a constraint.")
        S, m = COV.to_numpy(), MU.to_numpy()
        u = m @ w - delta / 2 * w @ S @ w
        expect.true(u >= best[0] - 1e-7, f"`long_only_utility(mu, cov, {delta}, 0.6)` has utility {u:.8f}; an allowed "
                    f"portfolio reaches {best[0]:.8f}. The solver stopped short.")


@check("A cap that binds and assets in another order", category="edge", concept="calc.constrained_solvers",
       feedback="Build the problem from cov aligned to mu; a cap below the unconstrained weights must bind exactly.")
def bounded_random(s):
    mu, cov = random_inputs(5, 20261204)
    cov = cov.loc[cov.index[::-1], cov.index[::-1]]
    for delta, cap in ((3.0, 0.3), (12.0, 1.0)):
        w = series(s, "long_only_utility", (mu, cov, delta, cap), f"mu, cov, {delta}, cap={cap}", mu.index)
        best = best_box(mu, cov, delta, cap)
        S, m = cov.loc[mu.index, mu.index].to_numpy(), mu.to_numpy()
        expect.true(w.min() >= -1e-6 and w.max() <= cap + 1e-6 and abs(w.sum() - 1) <= 1e-6,
                    f"`long_only_utility(mu, cov, {delta}, cap={cap})` breaks a constraint: {np.round(w, 6).tolist()}.")
        expect.true(m @ w - delta / 2 * w @ S @ w >= best[0] - 1e-7,
                    f"`long_only_utility(mu, cov, {delta}, cap={cap})` is not the best allowed portfolio.")


@check("Your tests pass on a correct utility_weights", concept="se.unit_tests",
       feedback="Work each expected value out without calling the function under test: a two-asset case by hand, the "
       "budget, or the return formula B/A + D / (A delta).")
def tests_sound(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests({"utility_weights": reference_weights}) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails against a correct `utility_weights` ({failed[0][1]})." if failed else "")


@check("Your tests catch a missing half and a missing budget", concept="se.unit_tests",
       feedback="Assert on exact weights for a case you worked by hand (dropping the half doubles the effective delta) "
       "and on the weights summing to one.")
def tests_catch(s):
    s.expect_tests_catch("utility_weights", faulty_no_half, "maximises mu'w - delta w'Sigma w, without the half")
    s.expect_tests_catch("utility_weights", faulty_no_budget, "ignores the budget, returning Sigma^-1 mu / delta")


@check("Inputs are left unchanged", category="quality", concept="opt.mvo_formulation",
       feedback="Align and solve into new objects; never reorder or write into mu or cov.")
def no_mutation(s):
    s.expect_no_mutation("utility_weights", MU.copy(), COV.copy(), 4.0)
    s.expect_no_mutation("long_only_utility", MU.copy(), COV.copy(), 4.0, 0.6)
