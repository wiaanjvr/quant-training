import numpy as np
import pandas as pd

from qcheck import check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_r = _nav[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().iloc[1:]
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = float(_c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"].reindex(_r.index).mean())
MU, COV = _r.mean() * 252, _r.cov() * 252


def random_inputs(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"F{i}" for i in range(n)]
    x = rng.normal(0, 1, (300, n)) @ rng.normal(0, 0.06, (n, n)) + rng.normal(0, 0.05, (300, n))
    cov = pd.DataFrame(np.cov(x, rowvar=False), index=names, columns=names)
    mu = pd.Series(rng.uniform(0.02, 0.10, n), index=names)
    return mu, cov


def bordered(mu, cov, target):
    """Independent formulation: solve the KKT system [[2 Sigma, A'], [A, 0]] [w, nu] = [0, b] directly."""
    s = cov.loc[mu.index, mu.index].to_numpy()
    n = len(mu)
    A = np.vstack([np.ones(n), mu.to_numpy()])
    K = np.block([[2 * s, A.T], [A, np.zeros((2, 2))]])
    sol = np.linalg.solve(K, np.r_[np.zeros(n), 1.0, target])
    return sol[:n]


def weights(s, name, args, label, index):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.Series), f"`{name}({label})` should return a pandas Series, but it returned {short(got)}.")
    expect.true(list(got.index) == list(index), f"`{name}({label})` should be indexed {list(index)}; it is indexed {list(got.index)}.")
    return got.to_numpy(dtype=float)


@check("Two assets, by hand", concept="port.mean_variance",
       feedback="Minimum variance: solve Sigma x = 1 and scale x to sum to one. For two assets the first weight is "
       "(sigma2^2 - sigma12) / (sigma1^2 + sigma2^2 - 2 sigma12).")
def two_assets(s):
    cov = pd.DataFrame([[0.04, 0.005], [0.005, 0.01]], index=["A", "B"], columns=["A", "B"])
    got = weights(s, "min_variance_weights", (cov,), "cov", cov.index)
    expect.seq_close(got, [0.125, 0.875], tol=1e-12, what="min_variance_weights(cov)")


@check("Minimum variance: every asset has the same marginal variance", category="numerical", concept="port.mean_variance",
       feedback="At the minimum-variance portfolio, Sigma w is the same number for every asset (that is what makes it "
       "the minimum under one budget constraint), and the weights sum to one.")
def gmv_condition(s):
    _, cov = random_inputs(6, 20261231)
    w = weights(s, "min_variance_weights", (cov,), "six_asset_cov", cov.index)
    marginal = cov.to_numpy() @ w
    expect.close(float(w.sum()), 1.0, tol=1e-12, what="min_variance_weights(cov).sum()")
    expect.true(np.ptp(marginal) < 1e-10 * np.abs(marginal).max(), f"Sigma w differs across assets: {np.round(marginal, 6).tolist()}.")


@check("Frontier weights hit the target with the least variance", concept="port.efficient_frontier",
       feedback="Combine Sigma^-1 1 and Sigma^-1 mu with lambda = (C - B m) / D and gamma = (A m - B) / D. The weights must "
       "sum to one, give expected return m, and match the solution of the full optimality system.")
def frontier(s):
    mu, cov = random_inputs(5, 20270101)
    for target in (0.05, 0.08, 0.12):
        w = weights(s, "frontier_weights", (mu, cov, target), f"mu, cov, {target}", mu.index)
        expect.seq_close(w, list(bordered(mu, cov, target)), tol=1e-9, what=f"frontier_weights(mu, cov, {target})")


@check("At the minimum-variance return, the frontier is the minimum-variance portfolio", category="edge",
       concept="port.efficient_frontier",
       feedback="The frontier's leftmost point has expected return B / A; its weights there are the global minimum-variance "
       "weights.")
def frontier_tip(s):
    mu, cov = random_inputs(5, 20270102)
    s_ = cov.to_numpy()
    a, b = np.linalg.solve(s_, np.ones(5)), np.linalg.solve(s_, mu.to_numpy())
    w = weights(s, "frontier_weights", (mu, cov, float(b.sum() / a.sum())), "mu, cov, B/A", mu.index)
    expect.seq_close(w, list(a / a.sum()), tol=1e-9, what="frontier_weights(mu, cov, B / A)")


@check("The four funds' tangency portfolio", concept="port.capital_market_line",
       feedback="Solve Sigma x = mu - rf and scale x to sum to one; at the tangency, Sigma w is proportional to mu - rf.")
def funds(s):
    w = weights(s, "tangency_weights", (MU, COV, RF), "mu, cov, rf", MU.index)
    x = np.linalg.lstsq(COV.to_numpy(), MU.to_numpy() - RF, rcond=None)[0]
    expect.seq_close(w, list(x / x.sum()), tol=1e-9, what="tangency_weights(mu, cov, rf)")


@check("No tangency portfolio when the minimum-variance return is below the risk-free rate", category="edge",
       concept="port.capital_market_line",
       feedback="If B / A is not above rf, the line from the risk-free rate touches the inefficient half of the frontier; "
       "the formula's weights then belong to the worst portfolio, so raise ValueError instead.")
def no_tangency(s):
    expect.raises(ValueError, s.fn("tangency_weights"), MU, COV, 0.06, what="tangency_weights(mu, cov, 0.06)")


@check("Inputs in different orders are matched by name", category="edge", concept="la.linear_systems",
       feedback="Reorder the covariance to mu's order (`cov.loc[mu.index, mu.index]`) before solving; return weights "
       "indexed like mu.")
def order(s):
    shuffled = COV.loc[["KGLD", "SGBE", "MWEI", "HAEF"], ["KGLD", "SGBE", "MWEI", "HAEF"]]
    w = weights(s, "tangency_weights", (MU, shuffled, RF), "mu, cov_in_another_order, rf", MU.index)
    x = np.linalg.lstsq(COV.to_numpy(), MU.to_numpy() - RF, rcond=None)[0]
    expect.seq_close(w, list(x / x.sum()), tol=1e-9, what="tangency_weights(mu, cov_in_another_order, rf)")


@check("Solved, not inverted", category="quality", concept="la.conditioning",
       feedback="An explicit inverse loses digits when the matrix is ill-conditioned (B1.3). `np.linalg.solve(cov, v)` gives "
       "Sigma^-1 v directly.")
def no_inverse(s):
    expect.true(not s.uses_call("inv") and not s.uses_call("pinv"),
                "Your code calls `inv` or `pinv`. Use `np.linalg.solve` for every Sigma^-1 v.")


@check("Inputs are left unchanged", category="quality", concept="port.mean_variance",
       feedback="Align and solve into new arrays; never write into mu or cov.")
def no_mutation(s):
    s.expect_no_mutation("tangency_weights", MU.copy(), COV.copy(), RF)
    s.expect_no_mutation("frontier_weights", MU.copy(), COV.copy(), 0.05)
