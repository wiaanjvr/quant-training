import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv")
T = sorted(_sec.loc[_sec["currency"] == "USD", "ticker"])
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
R = _px[T].pct_change().iloc[1:]
PRI = pd.read_csv("equilibrium_quarterly.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="expected_return")
FIELDS = {"turnover_naive": "number", "turnover_shrunk": "number", "turnover_resampled": "number", "replaced_shrunk": "number",
          "holdings_shrunk": "number", "most_stable": ("naive", "shrunk", "resampled"), "advice": "text"}
FEAS, OPT = 2e-4, 1e-4     # c5_definitions.md section 8: SCS at its defaults, clipped, misses by 1e-4

# Expectations of the resampled weights (c5b/c56_truth.py: 20,000 resamples, exact solves), in T's order, with the
# standard deviation of a single resample's weight.
TRUTH = {
    "2026-06-30": ([0.039409, 0.041498, 0.018459, 0.086744, 0.022312, 0.031132, 0.022358, 0.003189, 0.001013, 0.031585, 0.063281, 0.061258,
                    0.085909, 0.050929, 0.015595, 0.09171, 0.0069, 0.003985, 0.085011, 0.067449, 0.047211, 0.014428, 0.068792, 0.039843],
                   [0.047778, 0.048048, 0.03788, 0.03302, 0.040469, 0.045304, 0.040604, 0.017005, 0.009618, 0.045413, 0.047023, 0.04751,
                    0.033743, 0.048758, 0.035329, 0.026777, 0.024631, 0.018973, 0.034731, 0.045759, 0.048742, 0.034238, 0.045172, 0.047873]),
    "2026-09-30": ([0.056877, 0.043736, 0.029953, 0.091658, 0.052178, 0.061098, 0.038506, 0.005331, 0.001491, 0.019622, 0.092602, 0.077273,
                    0.073614, 0.031688, 0.016196, 0.052954, 0.005398, 0.02159, 0.073537, 0.037389, 0.03429, 0.014857, 0.047258, 0.020904],
                   [0.048457, 0.048405, 0.04476, 0.026973, 0.048674, 0.047658, 0.0475, 0.021794, 0.011675, 0.038834, 0.025389, 0.040876,
                    0.042938, 0.045269, 0.035835, 0.048816, 0.021913, 0.040133, 0.043049, 0.047303, 0.046425, 0.034669, 0.048711, 0.03965]),
}
# A player's mean quarterly turnover at 100 resamples: mean and spread across seeds (c56_truth.py, subsampled).
RESAMPLED_TURNOVER = (0.38103, 0.00981)


def quarter_ends(index):
    d = pd.Series(index, index=index)
    return [x for x in d.groupby([index.year, index.quarter]).max()
            if x == x + pd.offsets.BQuarterEnd(0) and index.get_loc(x) + 1 >= 252]


def qp(P, q, cap=0.10):
    """Exact min 1/2 x'Px + q'x s.t. 1'x = 1, 0 <= x <= cap (P positive definite): primal active-set method."""
    n = len(q)
    A = np.ones((1, n))
    G = np.vstack([-np.eye(n), np.eye(n)])
    h = np.r_[np.zeros(n), np.full(n, cap)]
    x = linprog(np.zeros(n), A_eq=A, b_eq=[1.0], bounds=[(0, cap)] * n, method="highs").x
    W = []
    for i in range(2 * n):
        if G[i] @ x >= h[i] - 1e-12 and np.linalg.matrix_rank(np.vstack([A, G[W + [i]]]), tol=1e-10) == 2 + len(W):
            W.append(i)
    for _ in range(1000):
        C = np.vstack([A, G[W]]) if W else A
        m = len(C)
        sol = np.linalg.lstsq(np.block([[P, C.T], [C, np.zeros((m, m))]]), np.r_[-(P @ x + q), np.zeros(m)], rcond=None)[0]
        p, lam = sol[:n], sol[n + 1:]
        if np.linalg.norm(p) <= 1e-13:
            if not W or lam.min() >= -1e-13:
                return np.clip(x, 0, cap)
            W.pop(int(np.argmin(lam)))
            continue
        alpha, block = 1.0, None
        for i in range(2 * n):
            if i not in W and G[i] @ p > 1e-15:
                t = (h[i] - G[i] @ x) / (G[i] @ p)
                if t < alpha:
                    alpha, block = max(t, 0.0), i
        x = x + alpha * p
        if block is not None:
            W.append(block)
    raise RuntimeError("reference solver did not converge")


def method_inputs(window, prior, method):
    """The annual (mu, Sigma) a method feeds to the optimiser, computed independently of the player's code."""
    mu = window.mean().to_numpy() * 252
    S = window.cov().to_numpy() * 252
    if method == "naive":
        return mu, S
    s2 = window.var().to_numpy() * 252 / (len(window) / 252)
    B = s2 / (s2 + 0.02 ** 2)
    sd = np.sqrt(np.diag(S))
    off = ~np.eye(len(S), dtype=bool)
    rbar = (S / np.outer(sd, sd))[off].mean()
    F = np.where(off, rbar * np.outer(sd, sd), S)
    return B * prior + (1 - B) * mu, 0.5 * S + 0.5 * F


def judge_rows(got, returns, priors, method, label):
    ends = quarter_ends(returns.index)
    expect.true(isinstance(got, pd.DataFrame), f"`recommendations({label})` should return a DataFrame; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == ends,
                f"`recommendations({label})` should have one row per quarter end, {ends[0].date()} to {ends[-1].date()} "
                f"({len(ends)} rows); its index is {short(list(got.index))}.")
    expect.equal(list(got.columns), list(returns.columns), what=f"list(recommendations({label}).columns)")
    for q in ends:
        w = got.loc[q].to_numpy(dtype=float)
        expect.true(w.min() >= -FEAS and w.max() <= 0.10 + FEAS and abs(w.sum() - 1) <= FEAS,
                    f"`recommendations({label})` on {q.date()} breaks a constraint (weights {w.min():.2e} to {w.max():.6f}, "
                    f"sum {w.sum():.8f}).")
        prior = None if priors is None else priors.loc[q].reindex(returns.columns).to_numpy(float)
        mu, S = method_inputs(returns.loc[:q].iloc[-252:], prior, method)
        ref = qp(4.0 * S, -mu)
        best, mine = ref @ mu - 2 * ref @ S @ ref, w @ mu - 2 * w @ S @ w
        expect.true(mine >= best - OPT, f"`recommendations({label})` on {q.date()}: utility {mine:.8f}, but the optimum for "
                    f"that quarter's {method} inputs is {best:.8f}.")
    return got


@check("The naive method, quarter by quarter", concept="port.estimation_error",
       feedback="Each quarter end uses the 252 returns ending that day: mean x 252, sample covariance x 252, then delta 4, "
       "long-only, fully invested, at most 10% each. Quarter ends are the quarters' last business days with a full window.")
def naive(s):
    judge_rows(s.call("recommendations", R, PRI, "naive"), R, PRI, "naive", "returns, priors, 'naive'")


@check("The shrunk method, quarter by quarter", concept="opt.shrinkage_inputs",
       feedback="Means: B = s^2 / (s^2 + 0.02^2) towards that quarter's prior, s the annual volatility over sqrt(years). "
       "Covariance: half the sample matrix plus half the constant-correlation target. Then the same optimiser.")
def shrunk(s):
    judge_rows(s.call("recommendations", R, PRI, "shrunk"), R, PRI, "shrunk", "returns, priors, 'shrunk'")


@check("No recommendation uses later data", category="correctness", concept="opt.implied_returns",
       feedback="A quarter's recommendation may use only the returns, and the prior, known on its date: the window ends on "
       "the quarter end and the prior is that date's row.")
def lookahead(s):
    s.expect_no_lookahead("recommendations", R, PRI, "shrunk", probes=4)


@check("Resampled weights agree with 20,000 resamples", category="numerical", concept="opt.resampling",
       feedback="Each resample draws as many whole days as the window has, with replacement, from rng alone; the "
       "recommendation is the plain average of the optimiser's weights over the resamples.")
def resampled(s):
    data = R.loc["2025-07-01":"2026-09-30"]
    B = 150
    got = s.call("recommendations", data, PRI, "resampled", rng=np.random.default_rng(20261205), n_resamples=B)
    expect.true(isinstance(got, pd.DataFrame) and [str(d.date()) for d in pd.DatetimeIndex(got.index)] == list(TRUTH),
                f"`recommendations(returns from 2025-07-01, ..., 'resampled')` should have rows for 2026-06-30 and 2026-09-30; "
                f"it returned {short(got)}.")
    for q, (mean, sd) in TRUTH.items():
        row = got.loc[pd.Timestamp(q), T].to_numpy(float)
        for i, t in enumerate(T):
            # A resample's weight is nearly always 0 or the 10% cap, so its average behaves like a share of successes;
            # the normal approximation holds only where neither outcome is rare (truth between 2% and 8%).
            if 0.02 <= mean[i] <= 0.08:
                se = math.sqrt(sd[i] ** 2 / B + sd[i] ** 2 / 20000)
                expect.estimate(float(row[i]), mean[i], se, z=4.5, what=f"the resampled weight of {t} on {q}")


class Rolling:
    """A generator stand-in whose every draw of positions is a different rotation of 0, 1, ..., n - 1: each call returns
    every row once, in a new order."""
    def __init__(self):
        self.calls = 0

    def _draw(self, high, size):
        self.calls += 1
        count = int(np.prod(size)) if size is not None else 1
        out = np.roll(np.arange(count) % high, 7 * self.calls)
        return out.reshape(size) if size is not None else int(out[0])

    def integers(self, low, high=None, size=None, *args, **kwargs):
        return self._draw(low if high is None else high, size)

    def choice(self, a, size=None, *args, **kwargs):
        return self._draw(a if np.isscalar(a) else len(a), size)


@check("A resample keeps each day's row whole", concept="stat.bootstrap",
       feedback="A resample draws whole days: every asset's return from the same day stays together. Drawn with a generator "
       "whose one draw reorders the days, a single resample holds the same days as the window, so its weights are the naive "
       "ones; drawing each column separately pairs one share's Monday with another's Friday and breaks the covariances.")
def whole_rows(s):
    data = R.loc["2025-10-01":"2026-09-30"]
    got = s.call("recommendations", data, PRI, "resampled", rng=Rolling(), n_resamples=1)
    judge_rows(got, data, PRI, "naive", "one quarter, 'resampled', one resample of reordered days")


@check("Resampling is reproducible and draws only from rng", category="quality", concept="se.reproducibility",
       feedback="Take rng as the only source of randomness: the same seed gives the same recommendation, another seed a "
       "different one, and nothing comes from np.random's global functions.")
def reproducible(s):
    data = R.loc["2025-10-01":"2026-09-30"]
    a = s.call("recommendations", data, PRI, "resampled", rng=np.random.default_rng(1), n_resamples=5)
    b = s.call("recommendations", data, PRI, "resampled", rng=np.random.default_rng(1), n_resamples=5)
    c = s.call("recommendations", data, PRI, "resampled", rng=np.random.default_rng(2), n_resamples=5)
    expect.true(np.allclose(a.to_numpy(float), b.to_numpy(float), atol=1e-9), "The same seed gave two different recommendations.")
    expect.true(not np.allclose(a.to_numpy(float), c.to_numpy(float), atol=1e-6), "Two different seeds gave the same recommendation.")
    expect.true(not s.uses_global_random(within="recommendations"), "`recommendations` draws from np.random's global state.")


@check("FINDINGS: the committee's comparison", concept="opt.shrinkage_inputs",
       feedback="Mean quarterly turnover is the mean of the row-to-row sums of absolute weight changes; the share replaced is "
       "half of it; the resampled figure uses the seed and the 100 resamples the brief gives.")
def findings(s):
    found = s.findings(FIELDS)
    turn = {}
    for method in ("naive", "shrunk"):
        W = [qp(4.0 * S, -mu) for mu, S in (method_inputs(R.loc[:q].iloc[-252:], PRI.loc[q].reindex(T).to_numpy(float), method)
                                            for q in quarter_ends(R.index))]
        turn[method] = float(np.abs(np.diff(np.array(W), axis=0)).sum(axis=1).mean())
        if method == "shrunk":
            holdings = int((W[-1] > 1e-4).sum())
    expect.close(found["turnover_naive"], turn["naive"], tol=5e-3, what='FINDINGS["turnover_naive"]')
    expect.close(found["turnover_shrunk"], turn["shrunk"], tol=5e-3, what='FINDINGS["turnover_shrunk"]')
    expect.close(found["replaced_shrunk"], turn["shrunk"] / 2, tol=2.5e-3, what='FINDINGS["replaced_shrunk"]')
    expect.equal(int(found["holdings_shrunk"]), holdings, what='FINDINGS["holdings_shrunk"]')
    expect.estimate(found["turnover_resampled"], RESAMPLED_TURNOVER[0], RESAMPLED_TURNOVER[1], what='FINDINGS["turnover_resampled"]')
    figures = {"naive": found["turnover_naive"], "shrunk": found["turnover_shrunk"], "resampled": found["turnover_resampled"]}
    expect.equal(found["most_stable"], min(figures, key=figures.get), what='FINDINGS["most_stable"]')


@check("Inputs are left unchanged", category="quality", concept="opt.shrinkage_inputs",
       feedback="Work on copies; never edit the caller's returns or priors.")
def no_mutation(s):
    s.expect_no_mutation("recommendations", R.loc["2025-07-01":].copy(), PRI.copy(), "shrunk")


def environment():
    """The 24 USD shares in the regime-change history, with equilibrium priors from their own market weights."""
    env = pd.read_parquet("regime_change_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    closes = env.pivot(index="date", columns="ticker", values="close")[T]
    rets = closes.pct_change().iloc[1:]
    f = pd.read_csv("fundamentals.csv")
    shares = f[f["fiscal_year"] == 2025].set_index("ticker")["shares_m"].reindex(T).to_numpy(float)
    rows = {}
    for q in quarter_ends(rets.index):
        S = rets.loc[:q].iloc[-252:].cov().to_numpy() * 252
        cap = closes.loc[q].to_numpy() * shares
        w = cap / cap.sum()
        rows[q] = 0.03 + 0.05 / (w @ S @ w) * S @ w
    return rets, pd.DataFrame.from_dict(rows, orient="index", columns=T)


@check("Hidden check", hidden=True, category="numerical", concept="port.estimation_error",
       feedback="A hidden market the code never saw, with its own priors. Every quarter's naive and shrunk recommendations must "
       "be the optimum for that quarter's inputs: check how the window, the standard errors and the constant-correlation "
       "target are computed, and that tickers are matched by label.")
def hidden_environment(s):
    rets, priors = environment()
    shuffled = priors[list(reversed(T))]
    judge_rows(s.call("recommendations", rets, shuffled, "naive"), rets, priors, "naive", "hidden market, 'naive'")
    judge_rows(s.call("recommendations", rets, shuffled, "shrunk"), rets, priors, "shrunk", "hidden market, 'shrunk'")


@check("Hidden check", hidden=True, category="edge", concept="opt.shrinkage_inputs",
       feedback="A hidden history that starts part-way through a quarter and ends part-way through another: only quarters "
       "whose last business day is in the data, with 252 returns up to it, are quarter ends.")
def hidden_partial(s):
    data = R.loc["2024-02-14":"2026-08-19"]
    judge_rows(s.call("recommendations", data, PRI, "naive"), data, PRI, "naive", "a shorter history, 'naive'")
