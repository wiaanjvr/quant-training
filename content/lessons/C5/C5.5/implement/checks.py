import numpy as np
import pandas as pd

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv").set_index("ticker")
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
_fx["USD"] = 1.0
USD = _px * _fx[_sec.loc[_px.columns, "currency"]].to_numpy()
SHARES = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
COV = USD.pct_change().iloc[1:].cov() * 252
T = list(USD.columns)
_caps = USD.iloc[-1].to_numpy() * SHARES.reindex(T).to_numpy()
W = pd.Series(_caps / _caps.sum(), index=T)
_S = COV.to_numpy()
VAR_M = float(W.to_numpy() @ _S @ W.to_numpy())
DELTA = 0.05 / VAR_M
PI = pd.Series(0.05 * (_S @ W.to_numpy()) / VAR_M, index=T)      # ERP x beta against the market (CAPM form)


def views(rows):
    P = pd.DataFrame(0.0, index=range(len(rows)), columns=T)
    for k, (long, short_, _q) in enumerate(rows):
        P.loc[k, long] = 1.0
        if short_:
            P.loc[k, short_] = -1.0
    return P, np.array([r[2] for r in rows])


def precision_form(P, Q, omega, tau):
    """Independent route: [(tau S)^-1 + P' Omega^-1 P]^-1 [(tau S)^-1 pi + P' Omega^-1 Q], valid for invertible Omega."""
    Pm = P[T].to_numpy()
    A = np.linalg.inv(tau * _S) + Pm.T @ np.linalg.inv(omega) @ Pm
    b = np.linalg.inv(tau * _S) @ PI.to_numpy() + Pm.T @ np.linalg.inv(omega) @ Q
    return np.linalg.solve(A, b)


def series(s, name, args, label, index):
    got = s.call(name, *args)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(index),
                f"`{name}({label})` should be a Series indexed like its input; it returned {short(got)}.")
    return got.to_numpy(dtype=float)


@check("Market weights from closes and shares", concept="opt.implied_returns",
       feedback="Capitalisation is the USD close times the shares in issue, matched by ticker; weights are capitalisations "
       "over their total.")
def weights(s):
    shuffled = SHARES.iloc[::-1]
    got = series(s, "market_weights", (USD.iloc[-1], shuffled), "usd_closes, shares", T)
    expect.seq_close(got, list(W), tol=1e-12, what="market_weights(usd_closes, shares)")


@check("Equilibrium returns are the CAPM line", concept="port.capm",
       feedback="delta = ERP / (w' Sigma w) and pi = delta Sigma w, which equals ERP times each share's beta against the "
       "market portfolio.")
def equilibrium(s):
    got = s.call("equilibrium", COV, W, 0.05)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`equilibrium(cov, w_mkt)` should return (delta, pi); it returned {short(got)}.")
    expect.close(got[0], DELTA, kind="numerical", what="equilibrium(cov, w_mkt)[0]")
    pi = got[1]
    expect.true(isinstance(pi, pd.Series) and list(pi.index) == T, f"`equilibrium(cov, w_mkt)[1]` should be a Series indexed like w_mkt.")
    expect.seq_close(pi.to_numpy(dtype=float), list(PI), tol=1e-10, what="equilibrium(cov, w_mkt)[1]")


@check("Another premium and covariance in another order", category="edge", concept="opt.implied_returns",
       feedback="Align cov to w_mkt's labels; delta scales with the premium you are given.")
def other_erp(s):
    rev = COV.loc[T[::-1], T[::-1]]
    got = s.call("equilibrium", rev, W, 0.04)
    expect.close(got[0], 0.04 / VAR_M, kind="numerical", what="equilibrium(cov_in_another_order, w_mkt, 0.04)[0]")
    expect.seq_close(got[1].to_numpy(dtype=float), list(PI * 0.8), tol=1e-10, what="equilibrium(cov_in_another_order, w_mkt, 0.04)[1]")


@check("The posterior with uncertain views", concept="opt.black_litterman",
       feedback="pi + tau S P' (P tau S P' + Omega)^-1 (Q - P pi), with P's columns matched to pi's labels. It must agree "
       "with the precision form whenever Omega is invertible.")
def uncertain(s):
    P, Q = views([("QLN", "BWS", 0.03), ("TMH", None, 0.01)])
    omega = np.diag([0.002, 0.004])
    got = series(s, "posterior", (PI, COV, P[T[::-1]], Q, omega, 0.05), "pi, cov, P, Q, omega", T)
    expect.seq_close(got, list(precision_form(P, Q, omega, 0.05)), tol=1e-9, what="posterior(pi, cov, P, Q, omega)")


@check("Views held with full confidence", category="edge", concept="opt.view_confidence",
       feedback="With Omega all zeros the precision form divides by zero; the update form does not. The posterior must "
       "then satisfy every view exactly: P mu = Q.")
def certain(s):
    P, Q = views([("SBT", "ELB", 0.03), ("HLD", None, 0.0)])
    got = series(s, "posterior", (PI, COV, P, Q, np.zeros((2, 2)), 0.05), "pi, cov, P, Q, zeros", T)
    expect.seq_close(P[T].to_numpy() @ got, list(Q), tol=1e-12, what="P @ posterior(pi, cov, P, Q, zeros)")
    # independent: the closest mu to pi in the prior's metric that satisfies P mu = Q (a bordered system)
    Pm, H = P[T].to_numpy(), np.linalg.inv(0.05 * _S)
    k = len(Pm)
    K = np.block([[H, Pm.T], [Pm, np.zeros((k, k))]])
    ref = np.linalg.solve(K, np.r_[H @ PI.to_numpy(), Q])[: len(T)]
    expect.seq_close(got, list(ref), tol=1e-8, what="posterior(pi, cov, P, Q, zeros)")


@check("No views, no change: the weights are the market's", concept="opt.black_litterman",
       feedback="(delta Sigma)^-1 pi = w_mkt exactly, because pi was built as delta Sigma w_mkt. Solve; do not invert.")
def market_back(s):
    got = series(s, "bl_weights", (PI, COV, DELTA), "pi, cov, delta", T)
    expect.seq_close(got, list(W), tol=1e-9, what="bl_weights(pi, cov, delta)")


@check("Weights from a posterior", category="numerical", concept="la.inverse",
       feedback="Solve (delta Sigma) w = mu with np.linalg.solve; the weights need not sum to one.")
def from_posterior(s):
    mu = PI + pd.Series(np.linspace(-0.01, 0.01, len(T)), index=T)
    got = series(s, "bl_weights", (mu.iloc[::-1], COV, DELTA), "mu_in_another_order, cov, delta", mu.index[::-1])
    ref = np.linalg.solve(DELTA * _S, mu.to_numpy())[::-1]
    expect.seq_close(got, list(ref), tol=1e-8, what="bl_weights(mu, cov, delta)")


@check("Inputs are left unchanged", category="quality", concept="opt.black_litterman",
       feedback="Align into new objects; never reorder or write into pi, cov, P or Q.")
def no_mutation(s):
    P, Q = views([("QLN", "BWS", 0.03)])
    s.expect_no_mutation("posterior", PI.copy(), COV.copy(), P.copy(), Q.copy(), np.array([[0.002]]), 0.05)
