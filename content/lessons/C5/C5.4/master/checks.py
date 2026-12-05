import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

_sec = pd.read_csv("securities.csv").set_index("ticker")
RAND = _sec[_sec["currency"] == "ZAR"].sort_index()
_px = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")[RAND.index]
COV = _px.pct_change().iloc[1:].cov() * 252
MANDATE = {"max_position": 0.15, "exclude": ["AVP", "CDG"], "max_sector": 0.25, "beta": (0.90, 1.05)}
FIELDS = {"volatility": "number", "beta_floor_price": "number", "sector_price": "number", "vol_per_beta_point": "number",
          "cost_of_band": "number", "advice": "text"}


def qp(P, A, b, G, h):
    """Exact min 1/2 x'Px s.t. Ax = b, Gx <= h: a primal active-set method from a linprog start. None if infeasible."""
    n = P.shape[0]
    start = linprog(np.zeros(n), A_ub=G, b_ub=h, A_eq=A, b_eq=b, bounds=[(None, None)] * n, method="highs")
    if start.status != 0:
        return None
    x = start.x
    W = []
    for i in range(len(G)):
        if G[i] @ x >= h[i] - 1e-12 and np.linalg.matrix_rank(np.vstack([A, G[W + [i]]]), tol=1e-10) == len(A) + len(W) + 1:
            W.append(i)
    for _ in range(2000):
        C = np.vstack([A] + ([G[W]] if W else []))
        m = len(C)
        sol = np.linalg.lstsq(np.block([[P, C.T], [C, np.zeros((m, m))]]), np.r_[-(P @ x), np.zeros(m)], rcond=None)[0]
        p, lam = sol[:n], sol[n + len(A):]
        if np.linalg.norm(p) <= 1e-13:
            if not W or lam.min() >= -1e-13:
                return x
            W.pop(int(np.argmin(lam)))
            continue
        alpha, block = 1.0, None
        for i in range(len(G)):
            if i not in W and G[i] @ p > 1e-15:
                t = (h[i] - G[i] @ x) / (G[i] @ p)
                if t < alpha:
                    alpha, block = max(t, 0.0), i
        x = x + alpha * p
        if block is not None:
            W.append(block)
    raise RuntimeError("reference solver did not converge")


def reference(cov, universe, mandate):
    """(weights, variance) of the exact minimum-variance portfolio, or None if the mandate is infeasible."""
    t = list(universe.index)
    n = len(t)
    S = cov.loc[t, t].to_numpy()
    A = [np.ones(n)] + [np.eye(n)[t.index(x)] for x in mandate.get("exclude", [])]
    b = [1.0] + [0.0] * len(mandate.get("exclude", []))
    G, h = [-np.eye(n)], [np.zeros(n)]
    if "max_position" in mandate:
        G.append(np.eye(n)); h.append(np.full(n, mandate["max_position"]))
    if "max_sector" in mandate:
        for k in sorted(set(universe["sector"])):
            G.append((universe["sector"] == k).to_numpy(float)[None, :]); h.append([mandate["max_sector"]])
    if "beta" in mandate:
        beta = universe["beta"].to_numpy(float)
        G += [-beta[None, :], beta[None, :]]
        h += [[-mandate["beta"][0]], [mandate["beta"][1]]]
    x = qp(2 * S, np.array(A), np.array(b), np.vstack(G), np.concatenate([np.atleast_1d(v) for v in h]))
    return None if x is None else (x, float(x @ S @ x))


def price(cov, universe, mandate, rule, h=1e-6):
    """Central difference of the exact minimum variance in the rule's limit, signed so that tightening is positive."""
    def moved(d):
        m = dict(mandate)
        if rule == "beta_floor":
            m["beta"] = (mandate["beta"][0] + d, mandate["beta"][1])
        elif rule == "beta_ceiling":
            m["beta"] = (mandate["beta"][0], mandate["beta"][1] + d)
        else:
            m[rule] = mandate[rule] + d
        return reference(cov, universe, m)[1]
    slope = (moved(h) - moved(-h)) / (2 * h)
    return max(slope if rule == "beta_floor" else -slope, 0.0)


def random_case(n, seed):
    rng = np.random.default_rng(seed)
    tickers = [f"Z{i:02d}" for i in range(n)]
    universe = pd.DataFrame({"sector": rng.choice(["Alpha", "Beta", "Gamma", "Delta"], n),
                             "beta": np.round(rng.uniform(0.4, 1.5, n), 2)}, index=tickers)
    market = rng.normal(0, 0.009, (600, 1))
    x = market * universe["beta"].to_numpy() + rng.normal(0, 0.012, (600, n)) * rng.uniform(0.5, 1.5, n)
    return pd.DataFrame(np.cov(x, rowvar=False) * 252, index=tickers, columns=tickers), universe


def judged(s, cov, universe, mandate, label):
    got = s.call("mandate_portfolio", cov, universe, mandate)
    expect.true(isinstance(got, dict) and {"weights", "volatility", "prices"} <= set(got),
                f"`mandate_portfolio({label})` should return a dict with 'weights', 'volatility' and 'prices'; it returned {short(got)}.")
    w = got["weights"]
    expect.true(isinstance(w, pd.Series) and list(w.index) == list(universe.index),
                f"`mandate_portfolio({label})['weights']` should be a Series indexed like the universe; it is {short(w)}.")
    v = w.to_numpy(dtype=float)
    t = list(universe.index)
    S = cov.loc[t, t].to_numpy()
    beta = universe["beta"].to_numpy(float)
    ok = v.min() >= -1e-6 and abs(v.sum() - 1) <= 1e-6
    ok &= all(abs(v[t.index(x)]) <= 1e-6 for x in mandate.get("exclude", []))
    ok &= "max_position" not in mandate or v.max() <= mandate["max_position"] + 1e-6
    ok &= "max_sector" not in mandate or all(v[(universe["sector"] == k).to_numpy()].sum() <= mandate["max_sector"] + 1e-6
                                             for k in set(universe["sector"]))
    ok &= "beta" not in mandate or mandate["beta"][0] - 1e-6 <= v @ beta <= mandate["beta"][1] + 1e-6
    expect.true(bool(ok), f"`mandate_portfolio({label})['weights']` = {np.round(v, 6).tolist()} breaks a rule of the mandate.")
    ref = reference(cov, universe, mandate)
    expect.true(v @ S @ v <= ref[1] * (1 + 1e-5), f"`mandate_portfolio({label})`: variance {v @ S @ v:.8f}, but a portfolio "
                f"meeting the mandate has {ref[1]:.8f}.")
    expect.close(float(got["volatility"]), math.sqrt(v @ S @ v), rel=1e-6, what=f"mandate_portfolio({label})['volatility']")
    rules = [r for r, k in (("max_position", "max_position"), ("max_sector", "max_sector"), ("beta_floor", "beta"),
                            ("beta_ceiling", "beta")) if k in mandate]
    prices = got["prices"]
    expect.true(isinstance(prices, dict) and sorted(prices) == sorted(rules),
                f"`mandate_portfolio({label})['prices']` should have exactly the keys {rules}; it is {short(prices)}.")
    for rule in rules:
        expect.close(float(prices[rule]), price(cov, universe, mandate, rule), rel=1e-3, tol=1e-8,
                     what=f"mandate_portfolio({label})['prices']['{rule}']")
    return got


@check("The Kloofwater portfolio and its prices", concept="opt.mandate_constraints",
       feedback="Minimise w' Sigma w subject to every rule; each price is the sum of the multipliers of that rule's rows, on "
       "the scale of w' Sigma w (not half of it), and zero for a rule that does not bind.")
def kloofwater(s):
    judged(s, COV, RAND, MANDATE, "cov, rand_universe, mandate")


@check("FINDINGS: what the rules cost", concept="calc.kkt",
       feedback="The beta floor's and the sector cap's prices from the Kloofwater portfolio; per 0.01 of beta, price x 0.01 "
       "/ (2 sigma); the cost of the band is the volatility with it less the volatility with no beta key at all.")
def findings(s):
    found = s.findings(FIELDS)
    x, V = reference(COV, RAND, MANDATE)
    vol = math.sqrt(V)
    free = math.sqrt(reference(COV, RAND, {k: v for k, v in MANDATE.items() if k != "beta"})[1])
    floor = price(COV, RAND, MANDATE, "beta_floor")
    expect.close(found["volatility"], vol, rel=1e-5, what='FINDINGS["volatility"]')
    expect.close(found["beta_floor_price"], floor, rel=1e-3, what='FINDINGS["beta_floor_price"]')
    expect.close(found["sector_price"], price(COV, RAND, MANDATE, "max_sector"), rel=1e-3, what='FINDINGS["sector_price"]')
    expect.close(found["vol_per_beta_point"], floor * 0.01 / (2 * vol), rel=1e-3, what='FINDINGS["vol_per_beta_point"]')
    expect.close(found["cost_of_band"], vol - free, rel=1e-4, what='FINDINGS["cost_of_band"]')


@check("Inputs are left unchanged", category="quality", concept="opt.linear_constraints",
       feedback="Build the problem from copies; never reorder the caller's cov or universe or edit the mandate.")
def no_mutation(s):
    s.expect_no_mutation("mandate_portfolio", COV.copy(), RAND.copy(), {k: (list(v) if isinstance(v, list) else v) for k, v in MANDATE.items()})


@check("Hidden check", hidden=True, category="numerical", concept="opt.bounds_constraints",
       feedback="A hidden universe where position caps and a beta ceiling bind. A price was wrong or the portfolio was not "
       "the least volatile allowed: the price of a rule applied to every company is the sum of the multipliers of all its "
       "rows, and a solver's loose tolerance shows up in both.")
def ceiling_case(s):
    cov, universe = random_case(10, 20270301)
    judged(s, cov, universe, {"max_position": 0.2, "max_sector": 0.5, "beta": (0.5, 0.70)}, "hidden problem")


@check("Hidden check", hidden=True, category="edge", concept="opt.infeasibility",
       feedback="A hidden mandate allows no portfolio at all. Report it with a ValueError beginning \"infeasible\" rather "
       "than returning a solver's best effort.")
def infeasible(s):
    cov, universe = random_case(8, 20270302)
    err = expect.raises(ValueError, s.fn("mandate_portfolio"), cov, universe, {"max_position": 0.1, "max_sector": 0.5},
                        what="mandate_portfolio(hidden problem)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("Hidden check", hidden=True, category="edge", concept="opt.mandate_constraints",
       feedback="A hidden mandate has only some of the rules (no beta band) and passes the covariance in another order. "
       "Return prices only for the rules the mandate has, and match the covariance to the universe by label.")
def partial(s):
    cov, universe = random_case(7, 20270303)
    cov = cov.iloc[::-1, ::-1]
    judged(s, cov, universe, {"exclude": ["Z01"], "max_sector": 0.4}, "hidden problem")
