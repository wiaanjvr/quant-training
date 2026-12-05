import math

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.optimize import linprog
from scipy.spatial.distance import squareform

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv").set_index("ticker")
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
_fx["USD"] = 1.0
RETURNS = (_px * _fx[_sec.loc[_px.columns, "currency"]].to_numpy()).pct_change().iloc[1:]
SPLIT = 391
METHODS = ["equal", "inverse_vol", "erc", "hrp", "min_variance"]
COLUMNS = ["in_sample_vol", "out_of_sample_vol", "effective_n", "largest_share"]
FIELDS = {"equal_out": "number", "hrp_out": "number", "min_variance_out": "number", "min_variance_holdings": "number",
          "hrp_effective_n": "number", "advice": "text"}


def hrp_reference(S):
    """Recursive statement of the firm's HRP (independent of an iterative version)."""
    sd = np.sqrt(np.diag(S))
    d = np.sqrt(np.clip((1 - S / np.outer(sd, sd)) / 2, 0, None))
    np.fill_diagonal(d, 0.0)
    order = list(leaves_list(linkage(squareform(d, checks=False), method="single")))
    w = np.zeros(len(S))

    def variance(idx):
        iv = 1 / np.diag(S)[idx]
        iv = iv / iv.sum()
        return iv @ S[np.ix_(idx, idx)] @ iv

    def allocate(idx, weight):
        if len(idx) == 1:
            w[idx[0]] = weight
            return
        left, right = idx[: len(idx) // 2], idx[len(idx) // 2:]
        a = 1 - variance(left) / (variance(left) + variance(right))
        allocate(left, weight * a)
        allocate(right, weight * (1 - a))

    allocate(order, 1.0)
    return w


def erc_reference(S):
    """Equal risk contribution by Newton's method on the convex problem, damped to stay positive."""
    n = len(S)
    y = np.ones(n) / np.sqrt(np.diag(S))
    for _ in range(200):
        step = np.linalg.solve(S + np.diag(1 / (n * y ** 2)), S @ y - 1 / (n * y))
        t = 1.0
        while np.any(y - t * step <= 0):
            t /= 2
        y -= t * step
        if np.abs(step).max() < 1e-16:
            break
    return y / y.sum()


def min_var_reference(S):
    """Exact long-only minimum variance by a primal active-set method from a feasible start."""
    n = len(S)
    x = np.full(n, 1 / n)
    A = np.ones((1, n))
    W = []
    for _ in range(1000):
        C = np.vstack([A] + ([-np.eye(n)[W]] if W else []))
        m = len(C)
        K = np.block([[2 * S, C.T], [C, np.zeros((m, m))]])
        sol = np.linalg.solve(K, np.r_[-2 * S @ x, np.zeros(m)])
        p, lam = sol[:n], sol[n + 1:]
        if np.abs(p).max() < 1e-15:
            if not W or lam.min() >= -1e-15:
                return x
            W.pop(int(np.argmin(lam)))
            continue
        alpha, block = 1.0, None
        for i in range(n):
            if i not in W and p[i] < 0:
                t = -x[i] / p[i]
                if t < alpha:
                    alpha, block = t, i
        x = x + alpha * p
        if block is not None:
            x[block] = 0.0
            W.append(block)
    raise RuntimeError("reference solver did not converge")


def reference_table(returns, split):
    S1 = returns.iloc[:split].cov().to_numpy() * 252
    S2 = returns.iloc[split:].cov().to_numpy() * 252
    n = len(S1)
    iv = 1 / np.sqrt(np.diag(S1))
    ws = {"equal": np.full(n, 1 / n), "inverse_vol": iv / iv.sum(), "erc": erc_reference(S1), "hrp": hrp_reference(S1),
          "min_variance": min_var_reference(S1)}
    rows = {k: [math.sqrt(w @ S1 @ w), math.sqrt(w @ S2 @ w), 1 / (w ** 2).sum(), (w * (S1 @ w) / (w @ S1 @ w)).max()]
            for k, w in ws.items()}
    return pd.DataFrame(rows, index=COLUMNS).T, ws


def random_returns(n, rows, seed):
    rng = np.random.default_rng(seed)
    market = rng.normal(0, 0.008, (rows, 1))
    x = market * rng.uniform(0.2, 1.6, n) + rng.normal(0, 0.012, (rows, n)) * rng.uniform(0.4, 1.4, n)
    return pd.DataFrame(x, index=pd.bdate_range("2024-01-01", periods=rows), columns=[f"S{i}" for i in range(n)])


def hrp_ok(s, cov, label):
    got = s.call("hrp_weights", cov)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(cov.index),
                f"`hrp_weights({label})` should be a Series indexed like cov; it returned {short(got)}.")
    expect.seq_close(got.to_numpy(dtype=float), list(hrp_reference(cov.to_numpy())), tol=1e-10, what=f"hrp_weights({label})")


def table_ok(s, returns, split, label):
    got = s.call("construction_table", returns, split)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == METHODS and set(COLUMNS) <= set(got.columns),
                f"`construction_table({label})` should be indexed {METHODS} with the columns {COLUMNS}; it returned {short(got)}.")
    ref, _ = reference_table(returns, split)
    for method in ["equal", "inverse_vol", "hrp", "erc"]:
        for col in COLUMNS:
            expect.close(float(got.loc[method, col]), float(ref.loc[method, col]), rel=1e-6, tol=1e-9,
                         what=f"construction_table({label}).loc['{method}', '{col}']")
    mv_in = float(got.loc["min_variance", "in_sample_vol"])
    expect.true(mv_in <= ref.loc["min_variance", "in_sample_vol"] * (1 + 5e-6),
                f"`construction_table({label})`: the minimum-variance portfolio's in-sample volatility is {mv_in:.7f}, but a "
                f"long-only portfolio reaches {ref.loc['min_variance', 'in_sample_vol']:.7f}.")
    expect.close(float(got.loc["min_variance", "out_of_sample_vol"]), float(ref.loc["min_variance", "out_of_sample_vol"]),
                 rel=1e-4, what=f"construction_table({label}).loc['min_variance', 'out_of_sample_vol']")
    for col in ("effective_n", "largest_share"):
        expect.close(float(got.loc["min_variance", col]), float(ref.loc["min_variance", col]), rel=1e-3,
                     what=f"construction_table({label}).loc['min_variance', '{col}']")


@check("HRP for the three asset-class funds and the sixty shares", concept="opt.hierarchical_risk_parity",
       feedback="Follow the firm's definition step by step: distances sqrt((1 - rho) / 2), single linkage on the condensed "
       "vector, leaves_list order, splits at len // 2, alpha = 1 - V_left / (V_left + V_right) with inverse-variance "
       "weights inside each part.")
def hrp_shares(s):
    hrp_ok(s, RETURNS.iloc[:SPLIT].cov() * 252, "the sixty shares' first-half cov")


@check("HRP on odd-sized and reordered problems", category="edge", concept="opt.hierarchical_risk_parity",
       feedback="With an odd number of assets the left part is the smaller (len // 2). The weights are indexed like cov, "
       "whatever order the dendrogram puts the assets in.")
def hrp_odd(s):
    for n, seed in ((7, 20270210), (2, 20270211)):
        cov = random_returns(n, 300, seed).cov() * 252
        hrp_ok(s, cov.iloc[::-1, ::-1], f"a {n}-asset cov")


@check("The sixty shares' table", concept="opt.equal_weight",
       feedback="Build each portfolio from the first 391 returns only, then measure it on both halves with the weights "
       "held fixed. Effective number 1 / sum(w^2); largest share on the first half's covariance.")
def shares_table(s):
    table_ok(s, RETURNS, SPLIT, "returns, 391")


@check("Another universe and another split", category="edge", concept="opt.risk_parity",
       feedback="Nothing in the table may be specific to the sixty shares or to 391: use `split` and the frame's own columns.")
def other_table(s):
    table_ok(s, random_returns(8, 260, 20270212), 150, "an eight-asset frame, 150")


@check("FINDINGS: the sixty shares out of sample", concept="opt.min_variance",
       feedback="Out-of-sample volatility is sqrt(w' S2 w) with the second half's covariance; minimum variance holds the "
       "shares with weights above 1e-6; HRP's effective number is 1 / sum(w^2).")
def findings(s):
    found = s.findings(FIELDS)
    ref, ws = reference_table(RETURNS, SPLIT)
    expect.close(found["equal_out"], ref.loc["equal", "out_of_sample_vol"], rel=1e-6, what='FINDINGS["equal_out"]')
    expect.close(found["hrp_out"], ref.loc["hrp", "out_of_sample_vol"], rel=1e-6, what='FINDINGS["hrp_out"]')
    expect.close(found["min_variance_out"], ref.loc["min_variance", "out_of_sample_vol"], rel=1e-4,
                 what='FINDINGS["min_variance_out"]')
    expect.equal(int(found["min_variance_holdings"]), int((ws["min_variance"] > 1e-6).sum()), what='FINDINGS["min_variance_holdings"]')
    expect.close(found["hrp_effective_n"], ref.loc["hrp", "effective_n"], rel=1e-6, what='FINDINGS["hrp_effective_n"]')


@check("Inputs are left unchanged", category="quality", concept="opt.hierarchical_risk_parity",
       feedback="Compute covariances and weights into new objects; never write into the caller's returns or cov.")
def no_mutation(s):
    frame = random_returns(5, 120, 20270213)
    s.expect_no_mutation("construction_table", frame.copy(), 60)
    s.expect_no_mutation("hrp_weights", frame.cov() * 252)
