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
_caps = _usd.iloc[-1].to_numpy() * _shares.reindex(T).to_numpy()
W_MKT = pd.Series(_caps / _caps.sum(), index=T)
REVISED = pd.read_csv("views_revised.csv")
FIELDS = {"sbt_tilt": "number", "elb_posterior": "number", "bws_long_only": "number", "qln_long_only": "number",
          "long_only_holdings": "number", "advice": "text"}
KEYS = ["delta", "prior", "posterior", "unconstrained", "long_only"]


def box_qp(H, g, cap):
    """Exact max g'x - 1/2 x'Hx s.t. sum(x) = 1, 0 <= x <= cap: a primal active-set method from equal weights."""
    n = len(g)
    x = np.full(n, 1.0 / n)
    lower, upper = set(), set()
    for _ in range(5000):
        fixed = sorted(lower | upper)
        free = [i for i in range(n) if i not in lower and i not in upper]
        C = np.vstack([np.ones((1, n))] + [np.eye(n)[[i]] for i in fixed]) if fixed else np.ones((1, n))
        m = len(C)
        sol = np.linalg.solve(np.block([[H, C.T], [C, np.zeros((m, m))]]), np.r_[g - H @ x, np.zeros(m)])
        p, lam = sol[:n], sol[n + 1:]
        if np.abs(p).max() < 1e-15:
            # multipliers of active bounds: for a lower bound a negative value, for an upper bound a positive one, means release
            signs = [(-lam[k] if fixed[k] in lower else lam[k]) for k in range(len(fixed))]
            if not fixed or min(signs) >= -1e-14:
                return x
            j = fixed[int(np.argmin(signs))]
            lower.discard(j)
            upper.discard(j)
            continue
        alpha, block, kind = 1.0, None, None
        for i in free:
            if p[i] < -1e-16 and -x[i] / p[i] < alpha:
                alpha, block, kind = -x[i] / p[i], i, "lower"
            if p[i] > 1e-16 and (cap - x[i]) / p[i] < alpha:
                alpha, block, kind = (cap - x[i]) / p[i], i, "upper"
        x = x + alpha * p
        if block is not None:
            x[block] = 0.0 if kind == "lower" else cap
            (lower if kind == "lower" else upper).add(block)
    raise RuntimeError("reference solver did not converge")


def reference(cov, w_mkt, views, erp=0.05, tau=0.05, cap=1.0):
    t = list(w_mkt.index)
    S = cov.loc[t, t].to_numpy()
    w = w_mkt.to_numpy()
    delta = erp / (w @ S @ w)
    pi = delta * S @ w
    mu = pi.copy()
    if len(views):
        P = np.array([[1.0 if x == v.long else -1.0 if (isinstance(v.short, str) and x == v.short) else 0.0 for x in t]
                      for v in views.itertuples()])
        c = views["confidence"].to_numpy(float)
        om = np.diag((1 - c) / c * np.einsum("ij,jk,ik->i", P, tau * S, P))
        mu = pi + tau * S @ P.T @ np.linalg.solve(P @ (tau * S) @ P.T + om, views["q"].to_numpy(float) - P @ pi)
    return {"delta": delta, "prior": pi, "posterior": mu, "unconstrained": np.linalg.solve(delta * S, mu),
            "long_only": box_qp(delta * S, mu, cap), "S": S}


def random_case(n, seed):
    rng = np.random.default_rng(seed)
    t = [f"Q{i}" for i in range(n)]
    x = rng.normal(0, 0.009, (500, 1)) * rng.uniform(0.5, 1.5, n) + rng.normal(0, 0.012, (500, n))
    cov = pd.DataFrame(np.cov(x, rowvar=False) * 252, index=t, columns=t)
    w = rng.dirichlet(np.ones(n) * 0.7)
    return cov, pd.Series(w, index=t)


def judged(s, cov, w_mkt, views, cap, label, erp=0.05, tau=0.05):
    got = s.call("bl_portfolio", cov, w_mkt, views, erp, tau, cap)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`bl_portfolio({label})` should return a dict with {KEYS}; it returned {short(got)}.")
    ref = reference(cov, w_mkt, views, erp, tau, cap)
    expect.close(got["delta"], ref["delta"], kind="numerical", what=f"bl_portfolio({label})['delta']")
    for key in ("prior", "posterior", "unconstrained"):
        series = got[key]
        expect.true(isinstance(series, pd.Series) and list(series.index) == list(w_mkt.index),
                    f"`bl_portfolio({label})['{key}']` should be a Series indexed like w_mkt; it is {short(series)}.")
        expect.seq_close(series.to_numpy(dtype=float), list(ref[key]), tol=1e-8, what=f"bl_portfolio({label})['{key}']")
    lo = got["long_only"]
    expect.true(isinstance(lo, pd.Series) and list(lo.index) == list(w_mkt.index),
                f"`bl_portfolio({label})['long_only']` should be a Series indexed like w_mkt; it is {short(lo)}.")
    x = lo.to_numpy(dtype=float)
    expect.true(x.min() >= -1e-6 and x.max() <= cap + 1e-6 and abs(x.sum() - 1) <= 1e-6,
                f"`bl_portfolio({label})['long_only']` breaks a constraint (fully invested, long-only, capped).")
    S, mu, d = ref["S"], ref["posterior"], ref["delta"]
    u = lambda v: mu @ v - d / 2 * v @ S @ v  # noqa: E731
    expect.true(u(x) >= u(ref["long_only"]) - 1e-7,
                f"`bl_portfolio({label})['long_only']` has utility {u(x):.9f}; an allowed portfolio reaches "
                f"{u(ref['long_only']):.9f}.")
    return got


@check("Eleanor's revised views under a 15% cap", concept="opt.black_litterman",
       feedback="Reverse-optimise, update with the views (update form), solve delta Sigma w = mu for the unconstrained "
       "weights, then maximise mu'w - delta / 2 w' Sigma w fully invested, long-only and capped.")
def revised(s):
    judged(s, COV, W_MKT, REVISED, 0.15, "cov, w_mkt, revised views, cap=0.15")


@check("FINDINGS: the revised views", concept="opt.view_confidence",
       feedback="SBT's tilt is its unconstrained weight minus its market weight; ELB's posterior is an excess return; the "
       "long-only figures come from the capped portfolio, counting weights above 0.0001.")
def findings(s):
    found = s.findings(FIELDS)
    ref = reference(COV, W_MKT, REVISED, cap=0.15)
    i = {t: T.index(t) for t in ("SBT", "ELB", "BWS", "QLN")}
    expect.close(found["sbt_tilt"], ref["unconstrained"][i["SBT"]] - W_MKT["SBT"], rel=1e-6, what='FINDINGS["sbt_tilt"]')
    expect.close(found["elb_posterior"], ref["posterior"][i["ELB"]], rel=1e-6, what='FINDINGS["elb_posterior"]')
    expect.close(found["bws_long_only"], ref["long_only"][i["BWS"]], tol=1e-6, what='FINDINGS["bws_long_only"]')
    expect.close(found["qln_long_only"], ref["long_only"][i["QLN"]], tol=1e-5, what='FINDINGS["qln_long_only"]')
    expect.equal(int(found["long_only_holdings"]), int((ref["long_only"] > 1e-4).sum()), what='FINDINGS["long_only_holdings"]')


@check("Inputs are left unchanged", category="quality", concept="opt.implied_returns",
       feedback="Build new arrays; never write into cov, w_mkt or the views table.")
def no_mutation(s):
    s.expect_no_mutation("bl_portfolio", COV.copy(), W_MKT.copy(), REVISED.copy(), 0.05, 0.05, 0.15)


@check("Hidden check", hidden=True, category="edge", concept="opt.implied_returns",
       feedback="A hidden case has no views at all. Then the posterior is the prior, the unconstrained weights are the "
       "market's, and so is the long-only portfolio whenever the cap allows the market's largest weight.")
def no_views(s):
    cov, w = random_case(8, 20270401)
    judged(s, cov, w, REVISED.iloc[:0], max(0.5, float(w.max()) + 0.01), "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="la.inverse",
       feedback="A hidden case holds its views with full confidence (Omega is zero). The posterior must meet them exactly; "
       "a formula that inverts Omega fails here.")
def certain(s):
    cov, w = random_case(8, 20270402)
    views = pd.DataFrame({"view": ["x", "y"], "long": ["Q1", "Q4"], "short": ["Q2", np.nan], "q": [0.02, 0.09],
                          "confidence": [1.0, 1.0]})
    judged(s, cov, w, views, 0.4, "hidden problem")


@check("Hidden check", hidden=True, category="numerical", concept="opt.black_litterman",
       feedback="A hidden case uses another premium and tau, mixed absolute and relative views and a tight cap. The "
       "long-only portfolio was not the best allowed or a stage used the wrong delta: the optimiser uses the same delta "
       "as the reverse optimisation.")
def mixed(s):
    cov, w = random_case(9, 20270403)
    views = pd.DataFrame({"view": ["a", "b", "c"], "long": ["Q0", "Q3", "Q7"], "short": [np.nan, "Q5", np.nan],
                          "q": [0.01, 0.04, 0.08], "confidence": [0.3, 0.7, 0.5]})
    judged(s, cov, w, views, 0.2, "hidden problem", erp=0.06, tau=0.1)
