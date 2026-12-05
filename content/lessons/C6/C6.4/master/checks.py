import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

RETURNS = pd.read_csv("kaltenbach_returns.csv", parse_dates=["date"]).set_index("date")
COV = RETURNS.cov()
VALUES = pd.read_csv("kaltenbach_positions.csv").set_index("ticker")["value_eur"].reindex(COV.index).fillna(0.0)
NOTE = {"underlying": "FNM", "notional": 2_000_000.0, "price": 1.035, "spot_ratio": 28.62 / 35.00, "coupon": 0.09,
        "barrier": 0.75}
FIELDS = {"normal_var99": "number", "normal_se99": "number", "t_var99": "number", "t_se99": "number",
          "paths_for_10000": "number", "dominant": ("simulation error", "model choice")}
REFERENCE = 20_000_000
# true quantile and density of everything's P&L (c6a/gen_c64.py: c64_truth.json, c64_hidden_truth.json)
TRUTH = {("normal", 0.99): (2550238.5, 2.3526146417757125e-08), ("t", 0.99): (2856403.3, 1.3033010502660972e-08),
         ("normal", 0.95): (1775282.1, 9.089556314175217e-08)}
_sd = np.array([0.015, 0.011, 0.020])
HIDDEN_COV = pd.DataFrame(np.outer(_sd, _sd) * np.array([[1, 0.5, 0.3], [0.5, 1, 0.6], [0.3, 0.6, 1]]),
                          index=list("ABC"), columns=list("ABC"))
HIDDEN_VALUES = pd.Series({"B": 3e6, "A": 4e6, "C": 0.0})
HIDDEN_NOTE = {"underlying": "C", "notional": 1.5e6, "price": 0.98, "spot_ratio": 0.92, "coupon": 0.06, "barrier": 0.80}
HIDDEN_TRUTH = {("normal", 0.95): (613956.1, 1.994617377362267e-07), ("t", 0.99): (1114437.0, 2.8429177137800557e-08)}


def true_se(c, density, n):
    a = 1 - c
    return math.sqrt(a * (1 - a) / n) / density


def call(s, args, seed, dist, label):
    got = s.call("mc_var", *args, rng=np.random.default_rng(seed), dist=dist)
    expect.true(isinstance(got, dict) and {"var", "se"} <= set(got),
                f"`mc_var({label})` should return a dict with 'var' and 'se'; it returned {short(got)}.")
    return float(got["var"]), float(got["se"])


def on_truth(s, args, truth, n, seed, dist, label):
    value, density = truth
    var, _ = call(s, args, seed, dist, label)
    expect.estimate(var, value, true_se(args[4], density, n) * math.sqrt(1 + n / REFERENCE), what=f"mc_var({label})['var']")


@check("The family's 99% VaR under both models", concept="risk.monte_carlo_var",
       feedback="One set of correlated draws for every factor, the note at maturity from its underlying's column, and for "
       "'t' the C6 sheet's multivariate t: every asset's draw in a scenario divided by one shared sqrt(W / 5), W chi-square "
       "with 5 degrees of freedom, times sqrt(3 / 5).")
def family(s):
    n = 100_000
    for dist, seed in (("normal", 20261225), ("t", 20261226)):
        on_truth(s, (VALUES, COV, NOTE, 21, 0.99, n), TRUTH[(dist, 0.99)], n, seed, dist,
                 f"values, cov, note, 21, 0.99, 100_000, rng, dist='{dist}'")


@check("The precision it claims is the precision it has", category="numerical", concept="prob.monte_carlo_error",
       feedback="Across forty runs with different seeds, the standard error you report should match how much the VaR "
       "actually moves from run to run, and both should match the true standard error, sqrt(a(1 - a)/n) / f(q).")
def honest_error(s):
    n, runs = 20_000, 40
    value, density = TRUTH[("normal", 0.95)]
    truth = true_se(0.95, density, n)
    pairs = [call(s, (VALUES, COV, NOTE, 21, 0.95, n), 20261300 + k, "normal", "values, cov, note, 21, 0.95, 20_000, rng")
             for k in range(runs)]
    reported = float(np.mean([se for _, se in pairs]))
    spread = float(np.std([v for v, _ in pairs], ddof=1))
    expect.true(0.75 * truth <= reported <= 1.33 * truth,
                f"Your reported standard error averaged {reported:,.0f} over {runs} runs of 20,000 scenarios; the true standard "
                f"error is about {truth:,.0f}.")
    expect.true(0.6 * truth <= spread <= 1.5 * truth,
                f"Your VaR moved by a standard deviation of {spread:,.0f} across {runs} seeds; a correct simulation of this "
                f"model moves by about {truth:,.0f}.")


@check("Reproducible, and drawn only from rng", category="quality", concept="se.reproducibility",
       feedback="Every draw, including the t model's shared chi-square, must come from the rng you are given.")
def reproducible(s):
    s.expect_reproducible("mc_var", VALUES, COV, NOTE, 21, 0.99, 2000, dist="t")
    expect.true(not s.uses_global_random(), "Your code draws from numpy's global random state somewhere; draw from `rng`.")


@check("FINDINGS for the family", concept="risk.simulation_design",
       feedback="FINDINGS must carry 99% figures from 200,000 to 2,000,000 scenarios of each model, within simulation error "
       "of the truth, with standard errors of the right size; the scenarios for EUR 10,000 follow from n x (se / 10,000)^2, "
       "with n the scenarios you used and se your own standard error.")
def findings(s):
    found = s.findings(FIELDS)
    n = 200_000
    for dist in ("normal", "t"):
        value, density = TRUTH[(dist, 0.99)]
        se = true_se(0.99, density, n) * math.sqrt(1 + n / REFERENCE)
        expect.estimate(found[f"{dist}_var99"], value, se, what=f'FINDINGS["{dist}_var99"]')
        # 0.12: a correct estimate from 2,000,000 scenarios is 0.32 se, less the noise of a batch estimate (20 batches)
        expect.true(0.12 * se <= found[f"{dist}_se99"] <= 1.6 * se,
                    f'FINDINGS["{dist}_se99"] is {found[f"{dist}_se99"]:,.0f}, but a correct standard error from 200,000 '
                    f"scenarios is about {se:,.0f}, and from 2,000,000 about {se / math.sqrt(10):,.0f} (it falls with the "
                    "square root of the number of scenarios).")
    # The player's standard error is itself an estimate (a 20-batch one is uncertain by about 16%), so the scenarios it
    # implies are judged against the player's own figure: paths = n x (se / 10,000)^2 with n within the brief's range.
    own = found["normal_se99"]
    implied = found["paths_for_10000"] * (10_000 / own) ** 2
    expect.true(190_000 <= implied <= 2_100_000,
                f'FINDINGS["paths_for_10000"] is {found["paths_for_10000"]:,.0f}; with your standard error of {own:,.0f} it '
                f"implies a run of {implied:,.0f} scenarios, outside the 200,000 to 2,000,000 you were asked for. The standard "
                "error falls with the square root of the number of scenarios: n x (se / 10,000)^2, with n the scenarios you used.")
    expect.true(found["dominant"] == "model choice",
                'FINDINGS["dominant"]: compare the gap between the two models with either standard error.')


@check("The report states both figures", concept="risk.monte_carlo_var",
       feedback="report.md needs Method, Results and Limitations (15 words or more each); Results must state the normal and "
       "t 99% VaR written from the computed values.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the normal 99% VaR": found["normal_var99"], "the t 99% VaR": found["t_var99"]})


@check("Hidden check", hidden=True, concept="risk.monte_carlo_var",
       feedback="A hidden portfolio of three assets given in a different order from its covariance, with a note on an "
       "asset it does not hold: your normal-model VaR is further from the truth than simulation error allows. Line the "
       "values up with the covariance by name and find the note's underlying by its name.")
def hidden_normal(s):
    n = 100_000
    on_truth(s, (HIDDEN_VALUES, HIDDEN_COV, HIDDEN_NOTE, 21, 0.95, n), HIDDEN_TRUTH[("normal", 0.95)], n, 20261227,
             "normal", "a hidden portfolio")


@check("Hidden check", hidden=True, category="numerical", concept="risk.simulation_design",
       feedback="The same hidden portfolio under the t model at 99%: your figure is further from the truth than simulation "
       "error allows. The shared chi-square must scale every asset in a scenario together, with sqrt(3/5) keeping the "
       "covariance unchanged.")
def hidden_t(s):
    n = 100_000
    on_truth(s, (HIDDEN_VALUES, HIDDEN_COV, HIDDEN_NOTE, 21, 0.99, n), HIDDEN_TRUTH[("t", 0.99)], n, 20261228, "t",
             "a hidden portfolio")
