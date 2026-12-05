import numpy as np
import pandas as pd

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv").set_index("ticker")
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
_fx["USD"] = 1.0
_usd = _px * _fx[_sec.loc[_px.columns, "currency"]].to_numpy()
_shares = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
COV = _usd.pct_change().iloc[1:].cov() * 252
T = list(COV.index)
S = COV.to_numpy()
_caps = _usd.iloc[-1].to_numpy() * _shares.reindex(T).to_numpy()
W = _caps / _caps.sum()
DELTA = 0.05 / (W @ S @ W)
PI = DELTA * S @ W
VIEWS = pd.read_csv("views.csv")
FIELDS = {"bws_posterior": "number", "bws_tilt": "number", "tmh_tilt": "number", "sbt_tilt": "number",
          "other_weights_unchanged": "bool", "cash": "number", "advice": "text"}


def reference(views, tickers, cov, tau=0.05):
    """Row by row: p_k, q_k and (1 - c) / c p_k' tau Sigma p_k."""
    Sx = cov.loc[tickers, tickers].to_numpy()
    rows, var = [], []
    for v in views.itertuples():
        p = np.array([1.0 if t == v.long else -1.0 if (isinstance(v.short, str) and t == v.short) else 0.0 for t in tickers])
        rows.append(p)
        var.append((1 - v.confidence) / v.confidence * float(p @ (tau * Sx) @ p))
    return np.array(rows), views["q"].to_numpy(float), np.array(var)


def matrices_ok(s, views, cov, label, tau=0.05):
    got = s.call("view_matrices", views, cov, tau)
    expect.true(isinstance(got, tuple) and len(got) == 3, f"`view_matrices({label})` should return (P, Q, omega); it returned {short(got)}.")
    P, Q, omega = got
    names = list(views["view"])
    tickers = list(cov.columns)
    expect.true(isinstance(P, pd.DataFrame) and list(P.index) == names and list(P.columns) == tickers,
                f"`view_matrices({label})[0]` should be a DataFrame indexed by the view names with the columns of cov; it is {short(P)}.")
    expect.true(isinstance(omega, pd.DataFrame) and list(omega.index) == names and list(omega.columns) == names,
                f"`view_matrices({label})[2]` should be a DataFrame indexed by view name both ways.")
    rP, rQ, rv = reference(views, tickers, cov, tau)
    expect.seq_close(P.to_numpy(dtype=float).ravel(), list(rP.ravel()), tol=0, what=f"view_matrices({label})[0]")
    expect.seq_close(pd.Series(Q).to_numpy(dtype=float), list(rQ), tol=0, what=f"view_matrices({label})[1]")
    expect.seq_close(omega.to_numpy(dtype=float).ravel(), list(np.diag(rv).ravel()), tol=1e-15,
                     what=f"view_matrices({label})[2]")


@check("Eleanor's views as matrices", concept="opt.view_confidence",
       feedback="P has +1 on the long share and -1 on the short one (none for an absolute view); Q is the q column; "
       "Omega is diagonal with (1 - c) / c times p' (tau Sigma) p for each view.")
def eleanor(s):
    matrices_ok(s, VIEWS, COV, "views, cov")


@check("Other views, tickers in another order, full confidence", category="edge", concept="opt.black_litterman",
       feedback="Columns follow cov's tickers in cov's order; a confidence of exactly 1 gives a variance of exactly 0.")
def others(s):
    views = pd.DataFrame({"view": ["a", "b", "c"], "long": ["PNF", "OKG", "GRB"], "short": [np.nan, "JNF", np.nan],
                          "q": [0.02, 0.01, 0.08], "confidence": [1.0, 0.25, 0.9]})
    order = T[::-1]
    matrices_ok(s, views, COV.loc[order, order], "three views, cov in reverse order", tau=0.1)


@check("A confidence outside (0, 1]", category="edge", concept="opt.view_confidence",
       feedback="Confidence 0 would mean an infinite variance and anything above 1 a negative one: raise ValueError.")
def bad_confidence(s):
    for c in (0.0, 1.2):
        bad = VIEWS.copy()
        bad.loc[1, "confidence"] = c
        expect.raises(ValueError, s.fn("view_matrices"), bad, COV, 0.05, what=f"view_matrices(views with a confidence of {c}, cov)")


@check("FINDINGS: the posterior and the tilts", concept="opt.black_litterman",
       feedback="Posterior: pi + tau S P' (P tau S P' + Omega)^-1 (Q - P pi). Weights: solve(delta S, mu). Each tilt is the "
       "weight minus the market weight; cash is one minus the weights' sum.")
def findings(s):
    found = s.findings(FIELDS)
    P, Q, v = reference(VIEWS, T, COV)
    mu = PI + 0.05 * S @ P.T @ np.linalg.solve(P @ (0.05 * S) @ P.T + np.diag(v), Q - P @ PI)
    w = np.linalg.solve(DELTA * S, mu)
    i = {t: T.index(t) for t in ("BWS", "TMH", "SBT")}
    expect.close(found["bws_posterior"], mu[i["BWS"]], rel=1e-6, what='FINDINGS["bws_posterior"]')
    for t in ("BWS", "TMH", "SBT"):
        expect.close(found[f"{t.lower()}_tilt"], w[i[t]] - W[i[t]], rel=1e-6, what=f'FINDINGS["{t.lower()}_tilt"]')
    expect.equal(bool(found["other_weights_unchanged"]), True, what='FINDINGS["other_weights_unchanged"]')
    expect.close(found["cash"], 1 - w.sum(), rel=1e-6, what='FINDINGS["cash"]')


@check("Inputs are left unchanged", category="quality", concept="opt.view_confidence",
       feedback="Build new matrices; never add columns to the views table or reorder cov.")
def no_mutation(s):
    s.expect_no_mutation("view_matrices", VIEWS.copy(), COV.copy(), 0.05)
