import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

BUY = pd.read_csv("buy_list.csv")
MANAGERS = pd.read_csv("managers.csv")
FIELDS = {"halberd_alpha": "number", "halberd_interval_low": "number", "halberd_interval_high": "number",
          "halberd_years_needed": "number", "halberd_verdict": ("skill", "luck", "cannot tell"), "skill_count": "number",
          "luck_count": "number", "star_manager": ("Greenshank Equity Income", "Shearwater Global Growth") + tuple(
              m for m in sorted(MANAGERS["manager"]) if m not in ("Greenshank Equity Income", "Shearwater Global Growth")),
          "star_verdict": ("skill", "luck", "cannot tell"), "star_probability": "number", "limitations": "text"}
H = BUY[BUY["manager"] == "Halberd Active Equity"]
INTERVAL = ((-0.05277, 0.00068), (0.03370, 0.00081))


def findings(s):
    return s.findings(FIELDS)


def regression(y, x):
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ coef
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for lag in (1, 2, 3):
        G = Xe[lag:].T @ Xe[:-lag]
        S = S + (1 - lag / 4) * (G + G.T)
    inv = np.linalg.inv(X.T @ X)
    return 12 * coef[0], 12 * math.sqrt((inv @ S @ inv)[0, 0]), math.sqrt(e @ e / (n - 2) * 12)


@check("Halberd's figures", concept="stat.power",
       feedback="Halberd's alpha and years needed come from the review's row; the years use its 1.4% fee as the edge and "
       "the residual volatility as the tracking error. Its verdict follows from a p-value of about 0.7.")
def halberd(s):
    found = findings(s)
    alpha, _, vol = regression(H["fund_return"].to_numpy(), H["benchmark_return"].to_numpy())
    expect.close(found["halberd_alpha"], alpha, kind="numerical", what='FINDINGS["halberd_alpha"]')
    z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
    expect.close(found["halberd_years_needed"], (z * vol / 0.014) ** 2, kind="numerical", what='FINDINGS["halberd_years_needed"]')
    expect.equal(found["halberd_verdict"], "cannot tell", what='FINDINGS["halberd_verdict"]')


@check("Halberd's bootstrap interval", category="numerical", concept="stat.block_bootstrap",
       feedback="`alpha_interval` on Halberd's months with blocks of 6, 5,000 resamples, level 0.90 and its own "
       "default_rng(20261201): about -0.053 to 0.034.")
def interval(s):
    found = findings(s)
    expect.estimate(found["halberd_interval_low"], INTERVAL[0][0], INTERVAL[0][1] * 1.02, what='FINDINGS["halberd_interval_low"]')
    expect.estimate(found["halberd_interval_high"], INTERVAL[1][0], INTERVAL[1][1] * 1.02, what='FINDINGS["halberd_interval_high"]')


@check("The counts", concept="stat.multiple_testing",
       feedback="Count the review's verdicts: one manager passes Holm's procedure with a positive alpha, and one more has a "
       "positive alpha with p below 0.05.")
def counts(s):
    found = findings(s)
    expect.equal(int(found["skill_count"]), 1, what='FINDINGS["skill_count"]')
    expect.equal(int(found["luck_count"]), 1, what='FINDINGS["luck_count"]')


@check("The star", concept="stat.shrinkage",
       feedback="The star is the manager with the highest alpha, whatever its p-value. Its probability is the review's "
       "posterior probability of a positive alpha, net of fees, under the prior N(0, 0.02^2): about 0.91.")
def star(s):
    found = findings(s)
    expect.equal(found["star_manager"], "Shearwater Global Growth", what='FINDINGS["star_manager"]')
    expect.equal(found["star_verdict"], "luck", what='FINDINGS["star_verdict"]')
    g = BUY[BUY["manager"] == "Shearwater Global Growth"]
    a, se, _ = regression(g["fund_return"].to_numpy(), g["benchmark_return"].to_numpy())
    k = 0.0004 / (0.0004 + se**2)
    expect.close(found["star_probability"], stats.norm.sf(0.0, k * a, math.sqrt((1 - k) * 0.0004)), kind="numerical", what='FINDINGS["star_probability"]')


@check("The limitations are stated", concept="stat.population_sample",
       feedback="A few sentences of your own: what a review of past, selected records can and cannot show.")
def limitations(s):
    found = findings(s)
    expect.true(len(found["limitations"].split()) >= 12, '`FINDINGS["limitations"]` should be at least 12 words.')


@check("Hidden check", hidden=True, category="correctness", concept="se.reproducibility",
       feedback="A hidden check reruns your own functions with the seeds the brief names. Your reported figures did not "
       "reproduce from them: every number must come from the code that made it, each random one from a fresh "
       "default_rng(20261201) as specified, never typed in or drawn from a generator shared with another calculation.")
def reproduces(s):
    found = findings(s)
    low, high = s.call("alpha_interval", H["fund_return"], H["benchmark_return"], 6, 5_000, 0.90, rng=np.random.default_rng(20261201))
    expect.close(found["halberd_interval_low"], low, tol=1e-12, what='FINDINGS["halberd_interval_low"] (your alpha_interval, as specified)')
    expect.close(found["halberd_interval_high"], high, tol=1e-12, what='FINDINGS["halberd_interval_high"] (your alpha_interval, as specified)')
    table = s.call("review", BUY, MANAGERS, rng=np.random.default_rng(20261201))
    expect.close(found["star_probability"], table.loc[found["star_manager"], "posterior_prob"], tol=1e-12, what='FINDINGS["star_probability"] (your review, as specified)')


@check("Hidden check", hidden=True, category="numerical", concept="stat.economic_significance",
       feedback="A hidden check compares the star's probability with the probability of an alpha above the fee. Yours "
       "matches the latter: the returns are NAV returns, already net of the fee, so a manager adds value after its fee "
       "when its alpha is above zero. Comparing a net alpha with the fee charges the fee twice.")
def fee_counted_once(s):
    found = findings(s)
    g = BUY[BUY["manager"] == "Shearwater Global Growth"]
    a, se, _ = regression(g["fund_return"].to_numpy(), g["benchmark_return"].to_numpy())
    k = 0.0004 / (0.0004 + se**2)
    above_fee = stats.norm.sf(0.012, k * a, math.sqrt((1 - k) * 0.0004))
    expect.true(abs(found["star_probability"] - above_fee) > 0.05, "The star's probability is the probability of an alpha above the fee.")
