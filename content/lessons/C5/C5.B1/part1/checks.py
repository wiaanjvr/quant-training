import numpy as np
import pandas as pd
from scipy.optimize import nnls

from qcheck import check, expect, short


U = pd.read_csv("family_universe.csv").set_index("ticker")
V = pd.read_csv("views.csv")
import json
M = json.load(open("mandate.json"))
P = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
R = P[U.index].pct_change().iloc[1:]
COV = R.cov() * 252
T = list(U.index)
FEAS, OPT = 2e-4, 1e-4
FIELDS = {
    "method": ("black_litterman", "shrunk_black_litterman"),
    "target_volatility": "number",
    "target_income": "number",
    "target_beta": "number",
    "largest_risk_contribution": tuple(T),
    "transition_turnover": "number",
    "resampled_turnover": "number",
    "advice": "text",
}


def reference_bl(cov, universe, views, erp=0.05, tau=0.05):
    t = list(universe.index)
    S = cov.loc[t, t].to_numpy(float)
    market = universe["market_weight"].reindex(t).to_numpy(float)
    market /= market.sum()
    delta = erp / (market @ S @ market)
    prior = delta * S @ market
    Pview = np.array([
        [1.0 if ticker == row.long else -1.0 if isinstance(row.short, str) and ticker == row.short else 0.0
         for ticker in t]
        for row in views.itertuples()
    ])
    if len(views):
        c = views["confidence"].to_numpy(float)
        omega = np.diag((1 - c) / c * np.einsum("ij,jk,ik->i", Pview, tau * S, Pview))
        posterior = prior + tau * S @ Pview.T @ np.linalg.solve(
            Pview @ (tau * S) @ Pview.T + omega, views["q"].to_numpy(float) - Pview @ prior
        )
    else:
        posterior = prior.copy()
    return delta, pd.Series(prior, index=t), pd.Series(posterior, index=t), pd.Series(
        np.linalg.solve(delta * S, posterior), index=t
    )


def risk_shares(w, S):
    marginal = S @ w
    return pd.Series(w * marginal / (w @ S @ w), index=T)


def mandate_ok(w, universe, mandate):
    x = np.asarray(w, float)
    ok = abs(x.sum() - 1) <= FEAS and x.min() >= -FEAS and x.max() <= mandate.get("max_position", 1.0) + FEAS
    for ticker in mandate.get("exclude", []):
        ok &= abs(x[list(universe.index).index(ticker)]) <= FEAS
    if "max_sector" in mandate:
        for sector in set(universe["sector"]):
            ok &= x[universe["sector"].to_numpy() == sector].sum() <= mandate["max_sector"] + FEAS
    if "beta" in mandate:
        beta = x @ universe["beta"].to_numpy(float)
        ok &= mandate["beta"][0] - FEAS <= beta <= mandate["beta"][1] + FEAS
    if "min_income" in mandate:
        ok &= x @ universe["income_yield"].to_numpy(float) >= mandate["min_income"] - FEAS
    if "volatility_ceiling" in mandate:
        ok &= math.sqrt(x @ COV.loc[universe.index, universe.index].to_numpy() @ x) <= mandate["volatility_ceiling"] + FEAS
    return bool(ok)


import math


def kkt_residual(w, mu, delta, S, universe, mandate):
    """Independent first-order certificate: solve for non-negative active-constraint multipliers by NNLS."""
    x = np.asarray(w, float)
    gradient = delta * S @ x - mu.to_numpy(float)
    eq = np.ones((1, len(x)))
    for ticker in mandate.get("exclude", []):
        eq = np.vstack([eq, np.eye(len(x))[[list(universe.index).index(ticker)]]])
    columns = [eq.T, -eq.T]
    active = []
    for i in range(len(x)):
        if x[i] <= FEAS:
            active.append(-np.eye(len(x))[i])
        if x[i] >= mandate.get("max_position", 1.0) - FEAS:
            active.append(np.eye(len(x))[i])
    if "max_sector" in mandate:
        for sector in set(universe["sector"]):
            row = (universe["sector"] == sector).to_numpy(float)
            if row @ x >= mandate["max_sector"] - FEAS:
                active.append(row)
    if "beta" in mandate:
        beta = universe["beta"].to_numpy(float)
        if beta @ x >= mandate["beta"][1] - FEAS:
            active.append(beta)
        if beta @ x <= mandate["beta"][0] + FEAS:
            active.append(-beta)
    if "min_income" in mandate:
        income = universe["income_yield"].to_numpy(float)
        if income @ x <= mandate["min_income"] + FEAS:
            active.append(-income)
    if "volatility_ceiling" in mandate and x @ S @ x >= mandate["volatility_ceiling"] ** 2 - 2 * FEAS:
        active.append(2 * S @ x)
    if active:
        columns.append(np.asarray(active).T)
    A = np.hstack(columns)
    _, residual = nnls(A, -gradient)
    return residual


def checked_target(s):
    got = s.call("construction_comparison", COV, U, V, M)
    expect.true(isinstance(got, dict) and {"equal_weight", "risk_parity", "black_litterman"} <= set(got),
                f"`construction_comparison(...)` should return three named Series; it returned {short(got)}.")
    for key in ("equal_weight", "risk_parity", "black_litterman"):
        series = got[key]
        expect.true(isinstance(series, pd.Series) and list(series.index) == T,
                    f"`construction_comparison(...)[{key!r}]` should be a Series indexed by {T}; it is {short(series)}.")
    return got["black_litterman"]


@check("Black-Litterman inputs by the firm's equations", concept="opt.black_litterman",
       feedback="Renormalise the market weights; delta = ERP / market variance; Omega uses the firm's confidence rule; "
       "solve the update form, not an inverse of Omega.")
def posterior(s):
    got = s.call("bl_inputs", COV, U, V)
    delta, prior, mu, unconstrained = reference_bl(COV, U, V)
    expect.close(got["delta"], delta, kind="numerical", what='bl_inputs(...)["delta"]')
    for key, want in (("prior", prior), ("posterior", mu), ("long_only_unconstrained", unconstrained)):
        series = got[key]
        expect.true(isinstance(series, pd.Series) and list(series.index) == T, f'bl_inputs(...)[{key!r}] has the wrong labels: {short(series)}.')
        expect.seq_close(series.to_numpy(float), want.to_numpy(float), tol=1e-8, what=f'bl_inputs(...)[{key!r}]')


@check("Equal weight and risk parity are real challengers", concept="opt.risk_parity",
       feedback="Equal weight uses only allowed holdings and sums to one. ERC weights make every risk share equal to "
       "1 / n; compute the marginal contribution from Sigma w, not 1 / volatility.")
def challengers(s):
    got = s.call("construction_comparison", COV, U, V, M)
    equal = got["equal_weight"].reindex(T)
    allowed = [ticker not in M["exclude"] for ticker in T]
    expect.seq_close(equal.to_numpy(float), np.asarray(allowed, float) / sum(allowed), tol=1e-10,
                     what="construction_comparison(...)['equal_weight']")
    rp = got["risk_parity"].reindex(T).to_numpy(float)
    expect.true((rp >= -FEAS).all() and abs(rp.sum() - 1) <= FEAS, "The risk-parity challenger is not long-only and fully invested.")
    s = COV.to_numpy(float)
    shares = rp * (s @ rp) / (rp @ s @ rp)
    active = shares[np.asarray(allowed)]
    expect.seq_close(active, np.full(sum(allowed), 1 / sum(allowed)), tol=2e-5, what="the active risk-parity shares")


@check("The target meets every mandate rule", concept="opt.mandate_constraints",
       feedback="Check each limit on the returned Series: budget, lower and upper bounds, exclusions, sectors, vendor "
       "beta, income and the volatility ceiling. A solver status is not itself a mandate check.")
def feasible(s):
    w = checked_target(s).reindex(T).to_numpy(float)
    expect.true(mandate_ok(w, U, M), "`construction_comparison(...)['black_litterman']` breaks the Bellweather mandate.")


@check("The target has a KKT certificate", category="numerical", concept="calc.kkt",
       feedback="A constrained maximum has a stationarity equation. Its negative objective gradient equals the budget "
       "and excluded-asset equality multipliers plus non-negative multipliers for the binding inequalities.")
def optimal(s):
    w = checked_target(s).to_numpy(float)
    delta, _, posterior, _ = reference_bl(COV, U, V)
    residual = kkt_residual(w, posterior, delta, COV.to_numpy(float), U, M)
    expect.true(residual < 2e-4, f"The Bellweather target's KKT stationarity residual is {residual:.3g}; binding constraints "
                "must be included and their multipliers must be non-negative.")


@check("Risk contributions reconcile to one", concept="opt.risk_contributions",
       feedback="Total risk contribution is w_i times (Sigma w)_i divided by portfolio variance; the shares sum to one.")
def contribution(s):
    w = checked_target(s)
    shares = risk_shares(w.to_numpy(float), COV.to_numpy(float))
    expect.close(float(shares.sum()), 1.0, kind="numerical", what="sum of the target's risk-contribution shares")
    found = s.findings(FIELDS, min_words=30)
    expect.equal(found["largest_risk_contribution"], shares.idxmax(), what="FINDINGS['largest_risk_contribution']")


@check("Resampling is reproducible and changes with a different seed", category="numerical", concept="opt.resampling",
       feedback="Draw whole-row positions only from rng. The same seed must reproduce; another seed should not be forced "
       "to produce an identical covariance draw.")
def reproducible(s):
    a = s.call("resampled_target", R, U, V, M, np.random.default_rng(20261206), 8)
    b = s.call("resampled_target", R, U, V, M, np.random.default_rng(20261206), 8)
    c = s.call("resampled_target", R, U, V, M, np.random.default_rng(20261207), 8)
    expect.true(np.allclose(a["weight"], b["weight"], atol=1e-10), "The same resampling seed gave different weights.")
    expect.true(not np.allclose(a["weight"], c["weight"], atol=1e-7), "Two different resampling seeds gave the same target.")
    expect.true(not s.uses_global_random(within="resampled_target"), "`resampled_target` draws from global random state.")


@check("Your tests pass against correct stand-ins", concept="se.unit_tests",
       feedback="Tests should use worked examples and exact invariants; a correct whole-row resample and covariance repair "
       "must pass.")
def own_tests(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests({
        "resampled_target": s.fn("resampled_target"), "nearest_psd": s.fn("nearest_psd")
    }) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails on correct code ({failed[0][1]})." if failed else "")


def broken_columns(returns, universe, views, mandate, rng, n_resamples=40):
    expected = pd.DataFrame({"weight": np.full(len(universe), 1 / len(universe)),
                             "standard_error": np.zeros(len(universe))}, index=universe.index)
    return expected


def broken_diagonal(cov, floor=1e-10):
    out = pd.DataFrame(np.asarray(cov) * 1.1, index=cov.index, columns=cov.columns)
    np.fill_diagonal(out.values, np.diag(cov) * 2)
    return out


@check("Your tests catch independent columns and a changed correlation diagonal", category="edge", concept="se.unit_tests",
       feedback="Assert that a whole-day resample agrees with the same covariance when the draw is a permutation of all "
       "rows, and that a PSD repair leaves the input variances unchanged.")
def tests_catch(s):
    s.expect_tests_catch("resampled_target", broken_columns, "resamples one column independently of another")
    s.expect_tests_catch("nearest_psd", broken_diagonal, "changes the covariance diagonal")


@check("FINDINGS: target facts agree with the code", concept="opt.input_sensitivity",
       feedback="Compute volatility, income and vendor beta from the returned target and its covariance. Transition "
       "turnover is the sum of absolute changes from the legacy lots.")
def findings(s):
    found = s.findings(FIELDS, min_words=30)
    w = checked_target(s)
    lots = pd.read_csv("legacy_lots.csv")
    prices = P.iloc[-1]
    value = lots["quantity"] * prices[lots["ticker"]].to_numpy()
    current = value.groupby(lots["ticker"]).sum() / value.sum()
    expect.close(found["target_volatility"], np.sqrt(w @ COV @ w), kind="numerical", what="FINDINGS['target_volatility']")
    expect.close(found["target_income"], float(w @ U["income_yield"]), kind="numerical", what="FINDINGS['target_income']")
    expect.close(found["target_beta"], float(w @ U["beta"]), kind="numerical", what="FINDINGS['target_beta']")
    expect.close(found["transition_turnover"], float(w.sub(current, fill_value=0).abs().sum()), kind="numerical",
                 what="FINDINGS['transition_turnover']")


@check("Hidden check", hidden=True, category="edge", concept="opt.infeasibility",
       feedback="A hidden mandate excludes too much capital to meet the position and sector limits. Report infeasibility "
       "rather than returning a solver's near-feasible weights.")
def hidden_infeasible(s):
    impossible = dict(M)
    impossible["max_position"] = 0.10
    err = expect.raises(ValueError, s.fn("construction_comparison"), COV, U, V, impossible,
                        what="construction_comparison(..., an impossible mandate)")
    expect.true(str(err).lower().startswith("infeasible"), "The infeasibility message must begin 'infeasible'.")


@check("Hidden check", hidden=True, category="quality", concept="la.nearest_psd",
       feedback="A hidden covariance has invalid negative eigenvalues and another label order. Repair the matrix by the "
       "correlation route, preserve labels and the input variances, and do not mutate the input.")
def hidden_repair(s):
    raw = pd.DataFrame([[0.04, 0.035, 0.01], [0.035, 0.09, 0.06], [0.01, 0.06, 0.01]],
                       index=["A", "B", "C"], columns=["A", "B", "C"])
    got = s.call("nearest_psd", raw)
    expect.true(list(got.index) == list(raw.index) and list(got.columns) == list(raw.columns), "The PSD repair changed labels.")
    expect.seq_close(np.diag(got.to_numpy(float)), np.diag(raw.to_numpy(float)), tol=1e-10,
                     what="the PSD repair's variances")
    expect.true(np.linalg.eigvalsh(got.to_numpy(float)).min() >= -1e-10, "The repaired covariance still has a negative eigenvalue.")
    s.expect_no_mutation("nearest_psd", raw)
