import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUNDS = ["MWEI", "SGBE", "KGLD"]
_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
COV = _nav[FUNDS].pct_change().iloc[1:].cov() * 252
COLUMNS = ["weight", "marginal", "contribution", "share"]


def random_cov(n, seed, hedge=False):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    market = rng.normal(0, 0.008, (600, 1))
    load = rng.uniform(0.3, 1.5, n)
    if hedge:
        load[0] = -0.6
    x = market * load + rng.normal(0, 0.01, (600, n)) * rng.uniform(0.3, 1.5, n)
    return pd.DataFrame(np.cov(x, rowvar=False) * 252, index=names, columns=names)


def report(s, weights, cov, label):
    got = s.call("risk_contributions", weights, cov)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(weights.index) and set(COLUMNS) <= set(got.columns),
                f"`risk_contributions({label})` should be a DataFrame indexed like the weights with the columns {COLUMNS}; "
                f"it returned {short(got)}.")
    return got


def weights_of(s, name, cov, label):
    got = s.call(name, cov)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(cov.index),
                f"`{name}({label})` should be a Series indexed {list(cov.index)}; it returned {short(got)}.")
    return got.to_numpy(dtype=float)


def check_erc(w, cov, label):
    S = cov.to_numpy()
    expect.true(w.min() > 0 and abs(w.sum() - 1) <= 1e-9, f"`equal_risk_weights({label})` should be positive and sum to "
                f"one; it gives {np.round(w, 6).tolist()}.")
    shares = w * (S @ w) / (w @ S @ w)
    worst = float(np.abs(shares - 1 / len(w)).max())
    expect.true(worst <= 1e-6, f"`equal_risk_weights({label})`: the risk shares are {np.round(shares, 7).tolist()}, up to "
                f"{worst:.2e} away from 1/{len(w)}.")


@check("The 60/40 report", concept="opt.risk_contributions",
       feedback="g = Sigma w, sigma = sqrt(w'g); marginal g / sigma, contribution w g / sigma, share w g / sigma^2. Match "
       "the weights to cov by label.")
def sixty_forty(s):
    w = pd.Series({"MWEI": 0.6, "SGBE": 0.4, "KGLD": 0.0})
    got = report(s, w, COV, "the 60/40, cov")
    S, v = COV.to_numpy(), w.to_numpy()
    g = S @ v
    vol = math.sqrt(v @ g)
    for col, ref in (("weight", v), ("marginal", g / vol), ("contribution", v * g / vol), ("share", v * g / vol ** 2)):
        expect.seq_close(got[col].to_numpy(dtype=float), list(ref), tol=1e-10, what=f"risk_contributions(...)['{col}']")


@check("Contributions add up, and a hedge has a negative share", concept="port.portfolio_variance",
       feedback="Euler: the contributions sum to the portfolio's volatility and the shares to one. A holding whose "
       "covariance with the portfolio is negative has a negative share; do not clip or take absolute values.")
def adds_up(s):
    cov = random_cov(6, 20270201, hedge=True)
    w = pd.Series([0.3, 0.1, 0.2, 0.15, 0.15, 0.1], index=cov.index)
    got = report(s, w, cov, "a six-asset portfolio, cov")
    v = w.to_numpy()
    vol = math.sqrt(v @ cov.to_numpy() @ v)
    expect.close(float(got["contribution"].sum()), vol, kind="numerical", what="risk_contributions(...)['contribution'].sum()")
    expect.close(float(got["share"].sum()), 1.0, tol=1e-9, what="risk_contributions(...)['share'].sum()")
    ref = v * (cov.to_numpy() @ v) / vol ** 2
    expect.seq_close(got["share"].to_numpy(dtype=float), list(ref), tol=1e-10, what="risk_contributions(...)['share']")


@check("The marginal contribution is a partial derivative", category="numerical", concept="calc.partial_derivatives",
       feedback="d sigma_p / d w_i with every other weight held fixed: (Sigma w)_i / sigma_p, which a central difference of "
       "the volatility confirms.")
def partial(s):
    cov = random_cov(5, 20270202)
    w = pd.Series([0.4, 0.3, 0.1, 0.1, 0.1], index=cov.index)
    got = report(s, w, cov, "a five-asset portfolio, cov")
    S, v, h = cov.to_numpy(), w.to_numpy(), 1e-6
    for i in range(5):
        e = np.zeros(5); e[i] = h
        fd = (math.sqrt((v + e) @ S @ (v + e)) - math.sqrt((v - e) @ S @ (v - e))) / (2 * h)
        expect.close(float(got["marginal"].iloc[i]), fd, rel=1e-6, tol=1e-9, what=f"risk_contributions(...)['marginal'].iloc[{i}]")


@check("Weights in a different order from cov", category="edge", concept="opt.risk_contributions",
       feedback="Index the report like the weights, and take cov.loc[weights.index, weights.index] before multiplying.")
def order(s):
    w = pd.Series({"KGLD": 0.2, "MWEI": 0.5, "SGBE": 0.3})
    got = report(s, w, COV, "weights in another order, cov")
    S = COV.loc[w.index, w.index].to_numpy()
    v = w.to_numpy()
    expect.seq_close(got["share"].to_numpy(dtype=float), list(v * (S @ v) / (v @ S @ v)), tol=1e-10,
                     what="risk_contributions(...)['share']")


@check("Inverse volatility", concept="opt.equal_weight",
       feedback="Each weight is 1 / sigma_i divided by the sum of 1 / sigma_j, with sigma_i the square root of the diagonal.")
def inverse_vol(s):
    w = weights_of(s, "inverse_volatility_weights", COV, "cov")
    x = 1 / np.sqrt(np.diag(COV.to_numpy()))
    expect.seq_close(w, list(x / x.sum()), tol=1e-12, what="inverse_volatility_weights(cov)")


@check("Equal risk for the three funds", concept="opt.risk_parity",
       feedback="Solve until every share w_i (Sigma w)_i / sigma_p^2 is a third, to within 1e-6, with positive weights "
       "summing to one. Verify with the contributions, not with the solver's status.")
def erc_funds(s):
    check_erc(weights_of(s, "equal_risk_weights", COV, "cov"), COV, "cov")


@check("Equal risk for eight assets, one of them a hedge", category="numerical", concept="opt.risk_parity",
       feedback="ERC is long-only: even an asset that hedges the others gets a positive weight, just enough for its "
       "contribution to equal the rest. Iterate to a tolerance of 1e-6 on the shares, or tighter.")
def erc_random(s):
    cov = random_cov(8, 20270203, hedge=True)
    check_erc(weights_of(s, "equal_risk_weights", cov, "an eight-asset cov"), cov, "an eight-asset cov")


@check("Two assets: equal risk is inverse volatility", category="edge", concept="opt.risk_parity",
       feedback="With two assets the shares are equal exactly when w_1 sigma_1 = w_2 sigma_2, whatever the correlation.")
def two(s):
    cov = COV.loc[["MWEI", "SGBE"], ["MWEI", "SGBE"]]
    w = weights_of(s, "equal_risk_weights", cov, "a two-fund cov")
    x = 1 / np.sqrt(np.diag(cov.to_numpy()))
    expect.seq_close(w, list(x / x.sum()), tol=1e-6, what="equal_risk_weights(two-fund cov)")


@check("Inputs are left unchanged", category="quality", concept="opt.risk_contributions",
       feedback="Compute into new objects; never write into the caller's weights or cov.")
def no_mutation(s):
    s.expect_no_mutation("risk_contributions", pd.Series({"MWEI": 0.6, "SGBE": 0.4, "KGLD": 0.0}), COV.copy())
    s.expect_no_mutation("equal_risk_weights", COV.copy())
