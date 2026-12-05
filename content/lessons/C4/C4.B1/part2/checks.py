import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

MODELS = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
ASSETS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
REGIMES = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FLAG = MODELS["flagship"]
WEIGHTS = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})


def white(y, X):
    """Normal equations; White's middle matrix as a sum of outer products."""
    D = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.solve(D.T @ D, D.T @ y)
    e = y - D @ b
    meat = sum(np.outer(d, d) * v ** 2 for d, v in zip(D, e))
    inv = np.linalg.inv(D.T @ D)
    return b, np.sqrt(np.diag(inv @ meat @ inv)), 1 - e @ e / ((y - y.mean()) ** 2).sum()


def ref_market(r, m, f):
    d = pd.concat([r, m, f], axis=1).dropna().to_numpy()
    b, se, _ = white(d[:, 0] - d[:, 2], d[:, 1] - d[:, 2])
    return {"alpha": 252 * b[0], "alpha_se": 252 * se[0], "beta": b[1], "outperformance": 252 * (d[:, 0] - d[:, 1]).mean(),
            "market_part": (b[1] - 1) * 252 * (d[:, 1] - d[:, 2]).mean(), "treynor": 252 * (d[:, 0] - d[:, 2]).mean() / b[1]}


def ref_factors(y, F):
    d = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    b, se, r2 = white(d["__y__"].to_numpy(), d[list(F.columns)].to_numpy())
    load = dict(zip(F.columns, b[1:]))
    return {"alpha": 252 * b[0], "alpha_se": 252 * se[0], "loadings": load,
            "contributions": {k: load[k] * 252 * d[k].mean() for k in F.columns}, "r2": r2}


def ref_regimes(a, b, regimes):
    d = pd.concat({"a": a, "b": b, "g": regimes}, axis=1).dropna()
    return {g: float(np.corrcoef(x["a"], x["b"])[0, 1]) for g, x in d.groupby("g")}


def ref_bets(w, cov):
    """Principal components by the singular value decomposition of the symmetric matrix."""
    w = w.reindex(cov.index).to_numpy(float)
    U, lam, _ = np.linalg.svd(cov.to_numpy(float))
    p = lam * (U.T @ w) ** 2
    p = p / p.sum()
    return 1 / np.sum(p ** 2)


MARKET = ref_market(FLAG, INDEX, RF)
FACTORS = ref_factors(FLAG - ASSETS["RF"], ASSETS[["EQUITY", "BOND", "GOLD"]])
COV = NAV[list(WEIGHTS.index)].pct_change().cov() * 252


def call_dict(s, name, *args, keys, label):
    got = s.call(name, *args)
    expect.true(isinstance(got, dict) and set(keys) <= set(got), f"`{name}({label})` should return a dict with {sorted(keys)}, but it returned {short(got)}.")
    return got


@check("The market split", concept="port.beta_estimation",
       feedback="Excess returns on both sides, White standard errors, alpha times 252; the market part is (beta - 1) times "
       "the market's mean excess return times 252, and Treynor the mean excess return times 252 over beta.")
def market(s):
    got = call_dict(s, "market_split", FLAG, INDEX, RF, keys=MARKET.keys(), label="flagship, index, rf")
    for key, value in MARKET.items():
        expect.close(got[key], value, kind="numerical", what=f'market_split(flagship, index, rf)["{key}"]')
    expect.true(abs(got["outperformance"] - got["alpha"] - got["market_part"]) < 1e-9,
                "`market_split(...)`: outperformance should equal alpha + market_part exactly; compute them on the same dates.")


@check("The asset-class split", concept="port.alpha",
       feedback="All three factors in one regression with an intercept, White standard errors; each contribution is the "
       "loading times the factor's mean over the same dates times 252, and with alpha they add up to the mean excess return.")
def factors(s):
    got = call_dict(s, "factor_split", FLAG - ASSETS["RF"], ASSETS[["EQUITY", "BOND", "GOLD"]],
                    keys=["alpha", "alpha_se", "loadings", "contributions", "r2"], label="flagship_excess, assets")
    for key in ("alpha", "alpha_se", "r2"):
        expect.close(got[key], FACTORS[key], kind="numerical", what=f'factor_split(...)["{key}"]')
    for name in ("EQUITY", "BOND", "GOLD"):
        expect.close(got["loadings"][name], FACTORS["loadings"][name], kind="numerical", what=f'factor_split(...)["loadings"]["{name}"]')
        expect.close(got["contributions"][name], FACTORS["contributions"][name], kind="numerical", what=f'factor_split(...)["contributions"]["{name}"]')


@check("The hedge, regime by regime", concept="port.correlation_instability",
       feedback="Join the two series and the regime labels on their dates, then the correlation within each regime; "
       "return a Series indexed by the regime label.")
def regimes(s):
    got = s.call("regime_correlation", ASSETS["EQUITY"], ASSETS["BOND"], REGIMES)
    expect.true(isinstance(got, pd.Series), f"`regime_correlation(...)` should return a Series, but it returned {short(got)}.")
    for label, value in ref_regimes(ASSETS["EQUITY"], ASSETS["BOND"], REGIMES).items():
        expect.close(got.get(label), value, tol=1e-9, what=f'regime_correlation(equity, bond, regimes)["{label}"]')


@check("The effective number of bets", concept="port.effective_bets",
       feedback="Eigen-decompose the covariance matrix; each component's share of the portfolio's variance is its "
       "eigenvalue times the squared exposure of the weights to its eigenvector, over w' Sigma w; return one over the sum "
       "of the squared shares. Match the weights to the matrix by label.")
def bets(s):
    shuffled = WEIGHTS[["KGLD", "SGBE", "MWEI", "HAEF"]]
    expect.close(s.call("effective_bets", shuffled, COV), ref_bets(WEIGHTS, COV), kind="numerical", what="effective_bets(weights, cov)")


@check("Nothing passed in is changed", category="quality", concept="la.pca",
       feedback="Join and decompose into new objects; never add columns to the caller's tables.")
def no_mutation(s):
    s.expect_no_mutation("factor_split", (FLAG - ASSETS["RF"]).copy(), ASSETS[["EQUITY", "BOND", "GOLD"]].copy())
    s.expect_no_mutation("effective_bets", WEIGHTS.copy(), COV.copy())


@check("Hidden check", hidden=True, category="correctness", concept="port.correlation_instability",
       feedback="A hidden check runs your regime correlation on a stress history the firm keeps, in which yields jump and "
       "shares and bonds fall together. Your figures did not match the correlation within each of its regimes.")
def rate_shock(s):
    m = pd.read_csv("rate_shock_market.csv", parse_dates=["date"]).set_index("date")
    y, yp = m["yield_usd_10y"], m["yield_usd_10y"].shift(1)
    bond = yp / 252 - (1 - (1 + yp / 2) ** -20) / yp * (y - yp)
    equity = m["index"].pct_change()
    got = s.call("regime_correlation", equity, bond, m["regime"])
    for label, value in ref_regimes(equity, bond, m["regime"]).items():
        expect.close(got.get(label), value, tol=1e-9, what="a stress regime")


@check("Hidden check", hidden=True, category="edge", concept="port.effective_bets",
       feedback="A hidden check uses matrices whose answers are known: two uncorrelated assets that contribute equal "
       "variance are two bets, and assets that all move with one factor are close to one.")
def known_bets(s):
    # Distinct eigenvalues throughout, so that every correct eigen-decomposition (eigh, eig, svd) gives the same answer.
    two = pd.DataFrame([[0.04, 0.0], [0.0, 0.09]], index=["a", "b"], columns=["a", "b"])
    expect.close(s.call("effective_bets", pd.Series({"b": 0.4, "a": 0.6}), two), 2.0, kind="numerical", what="two independent bets")
    one = pd.DataFrame(0.04 * np.full((3, 3), 0.99) + 0.04 * 0.01 * np.diag([1.0, 1.5, 2.0]), index=list("xyz"), columns=list("xyz"))
    w = pd.Series({"x": 0.3, "y": 0.3, "z": 0.4})
    expect.close(s.call("effective_bets", w, one), ref_bets(w, one), kind="numerical", what="one common factor")


@check("Hidden check", hidden=True, category="edge", concept="port.fama_french",
       feedback="A hidden check passes another model and factors in another order, with gaps. Use the dates all of them "
       "share and report each loading and contribution under its factor's name.")
def other_model(s):
    y = (MODELS["growth"] - ASSETS["RF"]).iloc[10:].copy()
    y.iloc[[50, 51]] = np.nan
    F = ASSETS[["GOLD", "EQUITY", "BOND"]].iloc[:-15]
    got = s.call("factor_split", y, F)
    ref = ref_factors(y, F)
    expect.close(got["alpha"], ref["alpha"], kind="numerical", what="alpha")
    for name in F.columns:
        expect.close(got["contributions"][name], ref["contributions"][name], kind="numerical", what=name)
