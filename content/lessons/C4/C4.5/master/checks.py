import itertools
import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
RET = _nav[FUNDS].pct_change().iloc[1:]
_usd = _curves[(_curves["currency"] == "USD") & (_curves["tenor"] == "3M")].set_index("date")["yield"]
MU, COV, RF = RET.mean() * 252, RET.cov() * 252, float(_usd.reindex(RET.index).mean())
FIELDS = {"capped_min_volatility": "number", "flagship_gap": "number", "tangency_sgbe": "number",
          "tangency_after_nudge": "bool", "tangency_share": "number", "advice": "text"}


def active_set(mu, sigma, cap, target):
    """Independent formulation: every assignment of each asset to zero, the cap or free; the free assets solve the
    equality-constrained problem in closed form; the best feasible assignment is the optimum (None if none)."""
    n, best = len(mu), None
    for state in itertools.product((0, 1, 2), repeat=n):
        free = [i for i in range(n) if state[i] == 1]
        fixed = np.array([cap if state[i] == 2 else 0.0 for i in range(n)])
        if free:
            g = sigma[np.ix_(free, range(n))] @ fixed
            rows = [np.ones(len(free))] + ([] if target is None else [mu[free]])
            rhs = [1 - fixed.sum()] + ([] if target is None else [target - fixed @ mu])
            k = len(rows)
            K = np.block([[sigma[np.ix_(free, free)], np.array(rows).T], [np.array(rows), np.zeros((k, k))]])
            try:
                sol = np.linalg.solve(K, np.r_[-g, rhs])
            except np.linalg.LinAlgError:
                continue
            w = fixed.copy()
            w[free] = sol[: len(free)]
        else:
            w = fixed
        if w.min() < -1e-10 or w.max() > cap + 1e-10 or abs(w.sum() - 1) > 1e-9:
            continue
        if target is not None and abs(w @ mu - target) > 1e-9:
            continue
        v = float(w @ sigma @ w)
        if best is None or v < best[0]:
            best = (v, w)
    return best


def random_problem(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    x = rng.normal(0, 0.01, (500, n)) + rng.normal(0, 0.006, (500, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    return pd.Series(rng.uniform(0.01, 0.09, n), index=names), cov


def frontier(s, mu, cov, targets, cap, label):
    got = s.call("constrained_frontier", mu, cov, targets, cap)
    expect.true(isinstance(got, pd.DataFrame) and got.shape == (len(targets), len(mu)) and list(got.columns) == list(mu.index),
                f"`constrained_frontier({label})` should be a DataFrame with one row per target and the columns "
                f"{list(mu.index)}; it returned {short(got)}.")
    return got.to_numpy(dtype=float)


def optimal(rows, mu, cov, targets, cap, label):
    sigma = cov.loc[mu.index, mu.index].to_numpy()
    m = mu.to_numpy()
    for row, target in zip(rows, targets):
        ref = active_set(m, sigma, cap, target)
        if ref is None:
            expect.true(bool(np.all(np.isnan(row))), f"`constrained_frontier({label})`: no allowed portfolio has an "
                        f"expected return of {target}, so its row should be NaN; it is {np.round(row, 4).tolist()}.")
            continue
        expect.true(not np.any(np.isnan(row)), f"`constrained_frontier({label})` gave NaN for the reachable target {target}.")
        expect.true(row.min() >= -1e-6 and row.max() <= cap + 1e-6 and abs(row.sum() - 1) <= 1e-6 and abs(row @ m - target) <= 1e-6,
                    f"`constrained_frontier({label})` for target {target}: the weights {np.round(row, 5).tolist()} break a "
                    "constraint (long-only, capped, fully invested, on target).")
        var = float(row @ sigma @ row)
        expect.true(var <= ref[0] * (1 + 1e-4) + 1e-12,
                    f"`constrained_frontier({label})` for target {target}: variance {var:.8f}, but an allowed portfolio has "
                    f"{ref[0]:.8f}. The solver stopped short of the minimum.")


@check("The funds' frontier under the mandate", concept="port.efficient_frontier",
       feedback="For each target: weights that sum to one, are between zero and the cap, give exactly the target return, "
       "and have the least variance of all such weights. Check your solver's answer against the constraints.")
def funds(s):
    targets = [0.045, 0.05, 0.052, 0.053]
    optimal(frontier(s, MU, COV, targets, 0.6, "mu, cov, targets, 0.6"), MU, COV, targets, 0.6, "mu, cov, targets, 0.6")


@check("A target the mandate cannot reach", category="edge", concept="port.efficient_frontier",
       feedback="With every weight at most the cap and none negative, expected returns are limited; a target outside "
       "that range has no portfolio, and its row is NaN rather than the nearest portfolio.")
def unreachable(s):
    rows = frontier(s, MU, COV, [0.06, -0.01], 0.6, "mu, cov, [0.06, -0.01], 0.6")
    expect.true(bool(np.all(np.isnan(rows))), f"Targets of 0.06 and -0.01 cannot be reached with these funds and a 60% cap; "
                f"their rows should be NaN, but they are {np.round(rows, 4).tolist()}.")


@check("FINDINGS: the mandate's frontier and the flagship", concept="port.efficient_frontier",
       feedback="The capped minimum-variance portfolio has no return target. The flagship's gap is its own volatility minus "
       "the volatility of the capped frontier portfolio with the flagship's expected return.")
def findings_frontier(s):
    found = s.findings(FIELDS)
    sigma, m = COV.to_numpy(), MU.to_numpy()
    expect.close(found["capped_min_volatility"], math.sqrt(active_set(m, sigma, 0.6, None)[0]), rel=1e-5,
                 what='FINDINGS["capped_min_volatility"]')
    w = np.array([0.40, 0.15, 0.35, 0.10])
    gap = math.sqrt(w @ sigma @ w) - math.sqrt(active_set(m, sigma, 0.6, float(w @ m))[0])
    expect.close(found["flagship_gap"], gap, rel=1e-4, what='FINDINGS["flagship_gap"]')


@check("FINDINGS: how far the tangency moves", concept="port.estimation_error",
       feedback="The unconstrained tangency is Sigma^-1 (mu - rf) scaled to sum to one. It exists only while the "
       "minimum-variance return B / A is above rf: test that after lowering SGBE's mu by sigma / sqrt(years), and in each "
       "bootstrap resample.")
def findings_tangency(s):
    found = s.findings(FIELDS)
    sigma, m = COV.to_numpy(), MU.to_numpy()
    x = np.linalg.lstsq(sigma, m - RF, rcond=None)[0]
    expect.close(found["tangency_sgbe"], x[2] / x.sum(), rel=1e-6, what='FINDINGS["tangency_sgbe"]')
    expect.true(found["tangency_after_nudge"] is False or found["tangency_after_nudge"] == False,  # noqa: E712
                'FINDINGS["tangency_after_nudge"]: compare the minimum-variance return with rf after the nudge.')
    expect.estimate(found["tangency_share"], 0.607, math.sqrt(0.6 * 0.4 / 1000) + 0.004, what='FINDINGS["tangency_share"]')


@check("Inputs are left unchanged", category="quality", concept="port.mean_variance",
       feedback="Build the problem from copies; never write into mu or cov.")
def no_mutation(s):
    s.expect_no_mutation("constrained_frontier", MU.copy(), COV.copy(), [0.05], 0.6)


@check("Hidden check", hidden=True, category="numerical", concept="port.efficient_frontier",
       feedback="A hidden problem with six assets and a tight cap. Some of your portfolios are either outside the "
       "constraints or not the least-variance portfolio for their target: check the solver's status and tolerances, and "
       "verify the answer rather than trusting it.")
def six_assets(s):
    mu, cov = random_problem(6, 20270106)
    lo, hi = float(mu.min()), float(mu.max())
    targets = list(np.round(np.linspace(lo + 0.002, hi - 0.004, 5), 6))
    optimal(frontier(s, mu, cov, targets, 0.35, "hidden problem"), mu, cov, targets, 0.35, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="port.efficient_frontier",
       feedback="A hidden problem has a covariance matrix whose rows are in a different order from mu, and targets at the "
       "very edge of what the cap allows. Match assets by name, and treat a target at the edge as reachable.")
def edges(s):
    mu, cov = random_problem(4, 20270107)
    cov = cov.loc[list(reversed(cov.index)), list(reversed(cov.index))]
    m = mu.to_numpy()
    top = float(np.sort(m)[-1] * 0.5 + np.sort(m)[-2] * 0.5)          # the highest return with a 50% cap
    targets = [round(top - 1e-7, 9), float(np.mean(m))]
    optimal(frontier(s, mu, cov, targets, 0.5, "hidden problem"), mu, cov.loc[mu.index, mu.index], targets, 0.5, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="port.mean_variance",
       feedback="A hidden problem allows every weight up to one (no cap in practice). The answer must still be long-only: "
       "where the unconstrained frontier would go short, the long-only frontier holds zero.")
def no_cap(s):
    mu, cov = random_problem(5, 20270108)
    targets = [float(np.quantile(mu, q)) for q in (0.3, 0.6, 0.9)]
    optimal(frontier(s, mu, cov, targets, 1.0, "hidden problem"), mu, cov, targets, 1.0, "hidden problem")
