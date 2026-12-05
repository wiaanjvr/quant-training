import json

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, linprog, minimize, nnls

from qcheck import check, expect, short


U = pd.read_csv("cap04_universe.csv").set_index("ticker")
C = pd.read_csv("cap04_covariance.csv", index_col=0)
V = pd.read_csv("cap04_views.csv")
M = json.load(open("cap04_mandate.json", encoding="utf-8"))
T = list(U.index)
FEAS = 2e-4


def reference_bl(covariance, universe, views, erp=.05, tau=.05):
    tickers = list(universe.index)
    sigma = covariance.loc[tickers, tickers].to_numpy(float)
    market = universe["market_weight"].to_numpy(float)
    market /= market.sum()
    delta = erp / float(market @ sigma @ market)
    prior = delta * sigma @ market
    P = np.array([
        [float(t == row.long) - float(bool(row.short) and t == row.short) for t in tickers]
        for row in views.itertuples()
    ])
    c = views["confidence"].to_numpy(float)
    tau_sigma = tau * sigma
    omega = np.diag((1 - c) / c * np.einsum("ij,jk,ik->i", P, tau_sigma, P))
    system = P @ tau_sigma @ P.T + omega
    gain = np.linalg.solve(system, P @ tau_sigma)
    posterior = prior + tau_sigma @ P.T @ np.linalg.solve(system, views["q"].to_numpy(float) - P @ prior)
    covariance_mean = tau_sigma - tau_sigma @ P.T @ gain
    return delta, prior, posterior, covariance_mean


def rows_and_bounds(universe, mandate):
    n = len(universe)
    G, h = [], []
    if "max_sector" in mandate:
        for sector in sorted(set(universe["sector"])):
            G.append((universe["sector"] == sector).to_numpy(float))
            h.append(mandate["max_sector"])
    beta = universe["vendor_beta"].to_numpy(float)
    if "beta" in mandate:
        G += [-beta, beta]
        h += [-mandate["beta"][0], mandate["beta"][1]]
    for code in sorted(mandate.get("max_currency", {})):
        G.append((universe["currency"] == code).to_numpy(float))
        h.append(mandate["max_currency"][code])
    lo = np.zeros(n)
    hi = np.full(n, mandate.get("max_position", 1.0))
    hi[[list(universe.index).index(t) for t in mandate.get("exclude", [])]] = 0.0
    return np.asarray(G, float).reshape(len(G), n), np.asarray(h, float), lo, hi


def feasible(weights, universe=U, mandate=M):
    G, h, lo, hi = rows_and_bounds(universe, mandate)
    x = np.asarray(weights, float)
    return (
        abs(x.sum() - 1) <= FEAS
        and np.all(x >= lo - FEAS)
        and np.all(x <= hi + FEAS)
        and (not len(G) or np.all(G @ x <= h + FEAS))
    )


def kkt_residual(weights, gradient, universe=U, mandate=M):
    x = np.asarray(weights, float)
    G, h, lo, hi = rows_and_bounds(universe, mandate)
    active = []
    for i in range(len(x)):
        if x[i] <= lo[i] + FEAS:
            active.append(-np.eye(len(x))[i])
        if x[i] >= hi[i] - FEAS:
            active.append(np.eye(len(x))[i])
    for row, limit in zip(G, h):
        if row @ x >= limit - FEAS:
            active.append(row)
    columns = [np.ones((len(x), 1)), -np.ones((len(x), 1))]
    if active:
        columns.append(np.asarray(active).T)
    _, residual = nnls(np.hstack(columns), -gradient)
    return residual


def checked_menu(s):
    got = s.call("portfolio_menu", C, U, V, M)
    expect.true(isinstance(got, dict) and set(got) == {"minimum_variance", "utility", "robust_utility", "default"},
                f"`portfolio_menu` returned the wrong shape: {short(got)}.")
    expect.equal(got["default"], "robust_utility", what="portfolio_menu['default']")
    for method in ("minimum_variance", "utility", "robust_utility"):
        w = got[method]
        expect.true(isinstance(w, pd.Series) and list(w.index) == T, f"{method} must be a Series in universe order.")
        expect.true(feasible(w), f"{method} breaks at least one mandate rule.")
    return got


@check("Black-Litterman inputs match the C5 update form", category="numerical", concept="opt.black_litterman",
       feedback="Renormalise market weights, compute delta and the implied prior, then use the posterior update. The covariance of the mean is not the predictive covariance.")
def black_litterman(s):
    got = s.call("bl_inputs", C, U, V)
    delta, prior, posterior, mean_cov = reference_bl(C, U, V)
    expect.close(got["delta"], delta, kind="numerical", what="bl_inputs(... )['delta']")
    for key, want in (("prior", prior), ("posterior", posterior)):
        expect.true(isinstance(got[key], pd.Series) and list(got[key].index) == T, f"{key} has the wrong labels.")
        expect.seq_close(got[key].to_numpy(), want, tol=2e-8, what=f"bl_inputs(... )[{key!r}]")
    matrix = got["posterior_variance"]
    expect.true(isinstance(matrix, pd.DataFrame) and list(matrix.index) == T and list(matrix.columns) == T,
                "posterior_variance should be a labelled covariance DataFrame.")
    expect.true(np.allclose(matrix.to_numpy(), mean_cov, rtol=1e-7, atol=1e-10),
                "The covariance of the mean does not match the update form.")
    no_views = s.call("bl_inputs", C, U, V.iloc[0:0])
    expect.true(np.allclose(no_views["posterior_variance"].to_numpy(), 0.05 * C.to_numpy()),
                "With no views the covariance of the posterior mean is still tau times the prior covariance.")


@check("Three methods are distinct and all meet the mandate", concept="opt.mandate_constraints",
       feedback="Each objective uses the same constraints but a different question. Minimum variance uses no return estimate; the robust objective uses the standard errors.")
def menu(s):
    got = checked_menu(s)
    expect.true(not np.allclose(got["minimum_variance"], got["utility"], atol=1e-5),
                "minimum_variance and utility unexpectedly return the same portfolio.")
    expect.true(not np.allclose(got["utility"], got["robust_utility"], atol=1e-5),
                "robust_utility must use the supplied standard errors.")


@check("Minimum variance satisfies KKT stationarity", category="numerical", concept="calc.kkt",
       feedback="The gradient is 2 Sigma w. Combine the budget equality and the non-negative multipliers for only those bounds and rows that bind.")
def minvar_kkt(s):
    got = checked_menu(s)["minimum_variance"]
    residual = kkt_residual(got.to_numpy(), 2 * C.to_numpy() @ got.to_numpy())
    expect.true(residual < 2e-4, f"The minimum-variance KKT residual is {residual:.3g}.")


@check("The utility portfolio satisfies KKT stationarity", category="numerical", concept="opt.mvo_formulation",
       feedback="For maximising mu'w - delta/2 w'Sigma w, stationarity of the negative objective uses delta Sigma w - mu plus budget and active-constraint multipliers.")
def utility_kkt(s):
    got = checked_menu(s)["utility"]
    mu = reference_bl(C, U, V)[2]
    residual = kkt_residual(got.to_numpy(), 8.0 * C.to_numpy() @ got.to_numpy() - mu)
    expect.true(residual < 2e-4, f"The utility KKT residual is {residual:.3g}.")


@check("Risk contributions are Euler-correct and reconcile", concept="opt.risk_contributions",
       feedback="Marginal risk is (Sigma w) / volatility. Total contribution is weight times that marginal, and contribution shares sum to one.")
def contributions(s):
    got = checked_menu(s)["robust_utility"]
    table = s.call("risk_contributions", got, C)
    expect.true(list(table.index) == T and list(table.columns) == ["weight", "marginal", "contribution", "share"],
                f"risk_contributions has the wrong labels or columns: {short(table)}.")
    sigma = np.sqrt(got @ C @ got)
    marginal = C.to_numpy() @ got.to_numpy() / sigma
    expect.seq_close(table["marginal"], marginal, tol=1e-8, what="marginal risk contributions")
    expect.close(float(table["contribution"].sum()), float(sigma), kind="numerical",
                 what="sum of total risk contributions")
    expect.close(float(table["share"].sum()), 1.0, kind="numerical", what="sum of contribution shares")


@check("Robust utility agrees with an independent SLSQP formulation", category="numerical",
       concept="opt.uncertainty_sets",
       feedback="The robust objective subtracts kappa times the norm of elementwise standard errors times weights. Compare objectives; different solvers need not return identical weights near a flat optimum.")
def robust_independent(s):
    got = checked_menu(s)["robust_utility"]
    mu = reference_bl(C, U, V)[2]
    sigma = C.to_numpy()
    errors = U["standard_error"].to_numpy()
    G, h, lo, hi = rows_and_bounds(U, M)
    lp = linprog(np.zeros(len(U)), A_ub=G, b_ub=h, A_eq=np.ones((1, len(U))), b_eq=[1],
                 bounds=list(zip(lo, hi)), method="highs")
    constraints = [
        LinearConstraint(np.ones((1, len(U))), [1], [1]),
        LinearConstraint(G, -np.inf, h),
    ]
    def objective(w):
        return -(float(mu @ w - np.linalg.norm(errors * w) - 4.0 * w @ sigma @ w))
    ref = minimize(objective, lp.x, method="SLSQP", bounds=Bounds(lo, hi), constraints=constraints,
                   options={"ftol": 1e-12, "maxiter": 1000})
    expect.true(ref.success, f"The independent SLSQP reference did not solve: {ref.message}.")
    player = float(mu @ got - np.linalg.norm(errors * got) - 4.0 * got @ C @ got)
    expect.true(player >= -ref.fun - 1e-4, f"The robust objective is {player:.8f}; the independent solve reaches {-ref.fun:.8f}.")


@check("The default is the robust construction", concept="opt.input_sensitivity",
       feedback="Calling construct_portfolio with no method must be the same requested method that portfolio_menu labels as its default.")
def default_method(s):
    mu = reference_bl(C, U, V)[2]
    got = s.call("construct_portfolio", mu, C, U, M, U["standard_error"])
    want = checked_menu(s)["robust_utility"]
    expect.seq_close(got.to_numpy(), want.to_numpy(), tol=3e-4, what="construct_portfolio's default")


@check("No optimiser input is changed", category="quality", concept="se.assertions",
       feedback="Align labels by creating Series or views; never assign into the supplied covariance, universe, views or mandate.")
def no_mutation(s):
    s.expect_no_mutation("portfolio_menu", C.copy(), U.copy(), V.copy(), dict(M))


@check("Unknown methods and impossible mandates fail honestly", category="edge", concept="opt.infeasibility",
       feedback="Do not silently fall back from an unknown method, and do not return a near-feasible solver point for an infeasible mandate.")
def failures(s):
    mu = reference_bl(C, U, V)[2]
    invalid = expect.raises(ValueError, s.fn("construct_portfolio"), mu, C, U, M, method="clever",
                            what="construct_portfolio(method='clever')")
    expect.true(str(invalid).lower().startswith("invalid"), f"The unknown-method message is {invalid!r}.")
    bad = dict(M)
    bad["max_position"] = .08
    infeasible = expect.raises(ValueError, s.fn("portfolio_menu"), C, U, V, bad,
                               what="portfolio_menu with an impossible mandate")
    expect.true(str(infeasible).lower().startswith("infeasible"), f"The infeasible message is {infeasible!r}.")


@check("Hidden check: missing or negative uncertainty is rejected", hidden=True, category="edge",
       concept="opt.uncertainty_sets",
       feedback="A robust objective needs finite, non-negative standard errors. Reject missing, negative or NaN inputs; do not treat them as zero uncertainty.")
def hidden_errors(s):
    mu = reference_bl(C, U, V)[2]
    errors = U["standard_error"].copy()
    errors.loc["ALD"] = -1.0
    err = expect.raises(ValueError, s.fn("construct_portfolio"), mu, C, U, M, errors,
                        what="construct_portfolio with a negative standard error")
    expect.true(str(err).lower().startswith("invalid"), f"The uncertainty error should begin 'invalid': {err}")


@check("Hidden check: labels may arrive in a different order", hidden=True, category="edge",
       concept="opt.mandate_constraints",
       feedback="Align expected returns, covariance, uncertainty and the universe by ticker. Input order is not portfolio order.")
def hidden_labels(s):
    prior = pd.Series(reference_bl(C, U, V)[1], index=T)
    got = s.call("construct_portfolio",
                 prior[::-1], C.loc[T[::-1], T[::-1]], U, M,
                 U["standard_error"][::-1], method="utility")
    expect.equal(list(got.index), T, what="the reordered-input portfolio's labels")
    base = s.call("construct_portfolio", prior, C, U, M,
                  U["standard_error"], method="utility")
    expect.seq_close(got.to_numpy(), base.to_numpy(), tol=3e-4, what="portfolio independent of input order")


@check("One robust construction finishes below five seconds", category="efficiency", concept="ds.benchmarking",
       feedback="One small mandate solve must be a bounded numerical problem. Avoid repeated global searches for a single portfolio.")
def performance(s):
    mu = reference_bl(C, U, V)[2]
    seconds = s.seconds("construct_portfolio", mu, C, U, M, U["standard_error"])
    expect.true(seconds < 5.0, f"One robust construction took {seconds:.3f} seconds; the limit is five.")
