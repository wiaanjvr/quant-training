import itertools
import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MU = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(FUNDS)
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252
RF = 0.03303


def min_var_enum(S, cap):
    """Every assignment of each asset to zero, the cap or free; the free assets solve the bordered system."""
    n, best = len(S), None
    for state in itertools.product((0, 1, 2), repeat=n):
        free = [i for i in range(n) if state[i] == 1]
        w = np.array([cap if state[i] == 2 else 0.0 for i in range(n)])
        if free:
            k = len(free)
            K = np.block([[2 * S[np.ix_(free, free)], np.ones((k, 1))], [np.ones((1, k)), np.zeros((1, 1))]])
            try:
                w[free] = np.linalg.solve(K, np.r_[-2 * S[np.ix_(free, range(n))] @ w, 1 - w.sum()])[:k]
            except np.linalg.LinAlgError:
                continue
        if w.min() < -1e-10 or w.max() > cap + 1e-10 or abs(w.sum() - 1) > 1e-9:
            continue
        if best is None or w @ S @ w < best[0]:
            best = (w @ S @ w, w)
    return best


def max_sharpe_enum(m, S, rf, cap):
    """y-transform, enumerated: each asset at zero (y_i = 0), at the cap (y_i = cap 1'y) or free; minimise y'Sy subject
    to those equalities and (m - rf)'y = 1; keep the feasible assignment with the least y'Sy."""
    n, e, best = len(m), m - rf, None
    for state in itertools.product((0, 1, 2), repeat=n):
        rows = [e]
        rhs = [1.0]
        for i in range(n):
            if state[i] == 0:
                rows.append(np.eye(n)[i]); rhs.append(0.0)
            elif state[i] == 2:
                rows.append(np.eye(n)[i] - cap); rhs.append(0.0)
        A = np.array(rows)
        k = len(A)
        K = np.block([[2 * S, A.T], [A, np.zeros((k, k))]])
        try:
            y = np.linalg.solve(K, np.r_[np.zeros(n), rhs])[:n]
        except np.linalg.LinAlgError:
            continue
        total = y.sum()
        if total <= 0 or y.min() < -1e-12 * total or y.max() > cap * total * (1 + 1e-10):
            continue
        if best is None or y @ S @ y < best[0]:
            best = (y @ S @ y, y / total)
    w = best[1]
    return w, (w @ m - rf) / math.sqrt(w @ S @ w)


def random_problem(n, seed):
    rng = np.random.default_rng(seed)
    names = [f"F{i}" for i in range(n)]
    x = rng.normal(0, 0.01, (500, n)) + rng.normal(0, 0.006, (500, 1))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)
    return pd.Series(rng.uniform(0.03, 0.10, n), index=names), cov


def series(s, name, args, label, index):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(index),
                f"`{name}({label})` should be a Series indexed {list(index)}; it returned {short(got)}.")
    return got.to_numpy(dtype=float)


def feasible(w, cap, label):
    expect.true(w.min() >= -1e-6 and w.max() <= cap + 1e-6 and abs(w.sum() - 1) <= 1e-6,
                f"`{label}` gives {np.round(w, 6).tolist()}, which breaks a constraint (fully invested, long-only, capped).")


def tangency(m, S, rf):
    x = np.linalg.solve(S, m - rf)
    return x / x.sum()


@check("The ex-ante Sharpe ratio", concept="port.sharpe",
       feedback="(mu'w - rf) / sqrt(w' Sigma w), annual inputs, with the weights matched to mu by label.")
def ratio(s):
    w = pd.Series({"KGLD": 0.1, "SGBE": 0.5, "MWEI": 0.4, "HAEF": 0.0})
    v = w.reindex(FUNDS).to_numpy()
    ref = (v @ MU.to_numpy() - RF) / math.sqrt(v @ COV.to_numpy() @ v)
    expect.close(s.call("sharpe_ratio", w, MU, COV, RF), ref, kind="numerical", what="sharpe_ratio(w, mu, cov, rf)")


@check("Long-only minimum variance", concept="opt.min_variance",
       feedback="Minimise w' Sigma w with sum(w) = 1 and 0 <= w <= cap. No expected returns are involved.")
def min_var(s):
    S = COV.to_numpy()
    for cap in (1.0, 0.6):
        w = series(s, "min_variance_weights", (COV, cap), f"cov, cap={cap}", COV.index)
        feasible(w, cap, f"min_variance_weights(cov, cap={cap})")
        best = min_var_enum(S, cap)[0]
        expect.true(w @ S @ w <= best * (1 + 1e-5), f"`min_variance_weights(cov, cap={cap})` has variance {w @ S @ w:.8f}; "
                    f"an allowed portfolio has {best:.8f}.")


@check("Long-only maximum Sharpe for the funds", concept="opt.max_sharpe",
       feedback="Scale so that the excess return is one: minimise y' Sigma y with (mu - rf)' y = 1 and y >= 0, then "
       "w = y / sum(y). Compare Sharpe ratios, not weights: the objective is flat near the top.")
def max_sharpe(s):
    w = series(s, "max_sharpe_weights", (MU, COV, RF, 1.0), "mu, cov, rf", MU.index)
    feasible(w, 1.0, "max_sharpe_weights(mu, cov, rf)")
    S, m = COV.to_numpy(), MU.to_numpy()
    best = max_sharpe_enum(m, S, RF, 1.0)[1]
    got = (w @ m - RF) / math.sqrt(w @ S @ w)
    expect.true(got >= best * (1 - 1e-5), f"`max_sharpe_weights(mu, cov, rf)` has Sharpe ratio {got:.7f}; an allowed "
                f"portfolio reaches {best:.7f}.")


@check("Maximum Sharpe with a cap that binds, assets in another order", category="edge", concept="opt.max_sharpe",
       feedback="A cap w_i <= c becomes y_i <= c sum(y) after scaling. Align cov to mu by label before solving.")
def capped(s):
    mu, cov = random_problem(5, 20261230)
    cov = cov.loc[cov.index[::-1], cov.index[::-1]]
    S, m = cov.loc[mu.index, mu.index].to_numpy(), mu.to_numpy()
    for cap in (0.3, 1.0):
        w = series(s, "max_sharpe_weights", (mu, cov, 0.03, cap), f"a five-asset problem, cap={cap}", mu.index)
        feasible(w, cap, f"max_sharpe_weights(..., cap={cap})")
        best = max_sharpe_enum(m, S, 0.03, cap)[1]
        got = (w @ m - 0.03) / math.sqrt(w @ S @ w)
        expect.true(got >= best * (1 - 1e-5), f"`max_sharpe_weights(..., cap={cap})` has Sharpe ratio {got:.7f}; an "
                    f"allowed portfolio reaches {best:.7f}.")


@check("No portfolio beats cash", category="edge", concept="opt.max_sharpe",
       feedback="When every allowed portfolio expects at most rf, the 'maximum Sharpe' would be a portfolio with a "
       "negative ratio, or the scaled problem has no solution. Raise ValueError instead of returning weights.")
def below_cash(s):
    expect.raises(ValueError, s.fn("max_sharpe_weights"), MU, COV, 0.09, 1.0, what="max_sharpe_weights(mu, cov, 0.09)")


@check("The sensitivity matrix", concept="opt.input_sensitivity",
       feedback="Differentiate w = x / 1'x with x = Sigma^-1 (mu - rf 1): dw/dmu' = (I - w 1') Sigma^-1 / (1'x). Rows are "
       "weights, columns the expected return that moves, both labelled like mu.")
def sensitivity(s):
    got = s.call("tangency_sensitivity", MU, COV, RF)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == FUNDS and list(got.columns) == FUNDS,
                f"`tangency_sensitivity(mu, cov, rf)` should be a 4 x 4 DataFrame labelled {FUNDS} both ways; it returned {short(got)}.")
    S, m = COV.to_numpy(), MU.to_numpy()
    h = 1e-6
    for j in range(4):
        up, down = m.copy(), m.copy()
        up[j] += h; down[j] -= h
        fd = (tangency(up, S, RF) - tangency(down, S, RF)) / (2 * h)
        for i in range(4):
            expect.close(float(got.iloc[i, j]), float(fd[i]), rel=1e-5, tol=1e-4,
                         what=f"tangency_sensitivity(mu, cov, rf).loc['{FUNDS[i]}', '{FUNDS[j]}']")


@check("The sensitivity matrix, any order", category="edge", concept="la.conditioning",
       feedback="Align cov to mu's labels first; the matrix is labelled like mu, whatever order cov came in.")
def sensitivity_order(s):
    mu, cov = random_problem(4, 20261231)
    got = s.call("tangency_sensitivity", mu, cov.loc[cov.index[::-1], cov.index[::-1]], 0.02)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(mu.index) and list(got.columns) == list(mu.index),
                f"`tangency_sensitivity` should be labelled like mu; it returned {short(got)}.")
    S, m = cov.to_numpy(), mu.to_numpy()
    w = tangency(m, S, 0.02)
    up = m.copy(); up[1] += 1e-6
    fd = (tangency(up, S, 0.02) - w) / 1e-6
    expect.seq_close(got.iloc[:, 1].to_numpy(dtype=float), list(fd), tol=1e-3, what="tangency_sensitivity(...).iloc[:, 1]")


@check("Inputs are left unchanged", category="quality", concept="opt.min_variance",
       feedback="Align and solve into new objects; never write into mu or cov.")
def no_mutation(s):
    s.expect_no_mutation("max_sharpe_weights", MU.copy(), COV.copy(), RF, 1.0)
    s.expect_no_mutation("tangency_sensitivity", MU.copy(), COV.copy(), RF)
