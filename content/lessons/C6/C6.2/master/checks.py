import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

KEYS = ("median_drawdown", "bad_drawdown", "prob_20", "median_longest")
FIELDS = {"mu": "number", "sigma": "number", "median_drawdown": "number", "bad_drawdown": "number", "prob_20": "number",
          "median_longest": "number", "observed": "number", "observed_share": "number",
          "verdict": ("unusually deep", "typical", "unusually shallow")}
REFERENCE_PATHS = 400_000
# True distributions from 400,000 paths each (c6a/c62_outlook_truth.py): value and density at the quantile.
TRUTH = {
    "A": {"median_drawdown": (-0.2028867, 5.22859), "bad_drawdown": (-0.3226428, 1.63493), "prob_20": (0.51541, None),
          "median_longest": (372.0, 0.0017952)},
    "B": {"median_drawdown": (-0.4191220, 2.78514), "bad_drawdown": (-0.6064402, 1.26863), "prob_20": (0.9894275, None),
          "median_longest": (861.0, 0.00080390)},
    "C": {"median_drawdown": (-0.0787411, 14.05099), "bad_drawdown": (-0.1269605, 3.75664),
          "median_longest": (169.0, 0.0040368)},
    "growth": {"median_drawdown": (-0.1985503, 5.36035), "bad_drawdown": (-0.3160261, 1.65496),
               "prob_20": (0.492195, None), "median_longest": (367.0, 0.0018216), "observed_share": (0.5887325, None)},
}
QUANTILE = {"median_drawdown": 0.5, "bad_drawdown": 0.10, "median_longest": 0.5}
GROWTH = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")["growth"]


def standard_error(key, truth, n):
    value, density = truth
    if density is None:
        se = math.sqrt(value * (1 - value) / n)
    else:
        q = QUANTILE[key]
        se = math.sqrt(q * (1 - q) / n) / density
        if key == "median_longest":
            se = math.sqrt(se ** 2 + 0.5 ** 2)  # the median of whole days moves in half-day steps
    return se * math.sqrt(1 + n / REFERENCE_PATHS)


def outlook(s, args, seed, label):
    got = s.call("drawdown_outlook", *args, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`drawdown_outlook({label})` should return a dict with the keys {', '.join(KEYS)}; it returned {short(got)}.")
    return got


def matches(got, truth, n, label):
    for key, ref in truth.items():
        expect.estimate(float(got[key]), ref[0], standard_error(key, ref, n), what=f'drawdown_outlook({label})["{key}"]')


@check("Five per cent a year with 14% volatility, over three years", concept="risk.drawdown_distribution",
       feedback="Daily simple returns with mean annual_return / 252 and standard deviation volatility / sqrt(252); each path "
       "starts at 1 as its first peak; the maximum drawdown is measured from the running peak and the longest time under "
       "water counts an unfinished episode to the last day.")
def known(s):
    matches(outlook(s, (0.05, 0.14, 756, 4000), 20261208, "0.05, 0.14, 756, 4000, rng"), TRUTH["A"], 4000,
            "0.05, 0.14, 756, 4000, rng")


@check("Reproducible, and drawn only from rng", category="quality", concept="risk.drawdown_distribution",
       feedback="Every draw must come from the rng passed in: the same seed must give the same outlook, another seed a "
       "different one, and nothing may use np.random's global functions.")
def reproducible(s):
    s.expect_reproducible("drawdown_outlook", 0.05, 0.14, 252, 500)
    expect.true(not s.uses_global_random(), "Your code draws from numpy's global random state somewhere; draw from `rng`.")


@check("No volatility: exact answers", category="edge", concept="risk.max_drawdown",
       feedback="With zero volatility every path is the same: a rising one never falls (all four figures 0), and a falling "
       "one is under water from the first day to the last, with a drawdown of (1 + annual_return / 252) ** days - 1.")
def deterministic(s):
    up = outlook(s, (0.05, 0.0, 252, 50), 1, "0.05, 0.0, 252, 50, rng")
    for key in KEYS:
        expect.close(float(up[key]), 0.0, tol=1e-12, what=f'drawdown_outlook(0.05, 0.0, 252, 50, rng)["{key}"]')
    down = outlook(s, (-0.10, 0.0, 252, 50), 1, "-0.10, 0.0, 252, 50, rng")
    fall = (1 - 0.10 / 252) ** 252 - 1
    expect.close(float(down["median_drawdown"]), fall, rel=1e-9, what='drawdown_outlook(-0.10, 0.0, 252, 50, rng)["median_drawdown"]')
    expect.close(float(down["bad_drawdown"]), fall, rel=1e-9, what='drawdown_outlook(-0.10, 0.0, 252, 50, rng)["bad_drawdown"]')
    expect.close(float(down["prob_20"]), 0.0, tol=1e-12, what='drawdown_outlook(-0.10, 0.0, 252, 50, rng)["prob_20"]')
    expect.close(float(down["median_longest"]), 252.0, tol=1e-9,
                 what='drawdown_outlook(-0.10, 0.0, 252, 50, rng)["median_longest"]')


@check("FINDINGS for the Growth model", concept="risk.drawdown_distribution",
       feedback="mu and sigma are Growth's mean daily return x 252 and sample standard deviation x sqrt(252); the outlook "
       "uses them over 756 days with at least 20,000 paths; observed is Growth's own maximum drawdown, and the verdict "
       "follows from the share of paths that fell at least as far.")
def findings(s):
    found = s.findings(FIELDS)
    r = GROWTH.pct_change().dropna().to_numpy()
    expect.close(found["mu"], r.mean() * 252, rel=1e-9, what='FINDINGS["mu"]')
    expect.close(found["sigma"], r.std(ddof=1) * math.sqrt(252), rel=1e-9, what='FINDINGS["sigma"]')
    x = GROWTH.to_numpy()
    observed = float((x / np.maximum.accumulate(x) - 1).min())
    expect.close(found["observed"], observed, rel=1e-9, what='FINDINGS["observed"]')
    matches(found, TRUTH["growth"], 20_000, "Growth, 756 days")
    expect.true(found["verdict"] == "typical",
                'FINDINGS["verdict"]: about 59% of paths fall at least as far as Growth did, which is neither fewer than 10% '
                "nor more than 90%.")


@check("The report states the outlook and the history", concept="risk.max_drawdown",
       feedback="report.md needs Method, Results and Limitations (15 words or more each); Results must state the median "
       "simulated drawdown and Growth's actual one, written from the computed values.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the median simulated drawdown": found["median_drawdown"],
                               "Growth's actual drawdown": found["observed"]})


@check("Hidden check", hidden=True, concept="risk.drawdown_distribution",
       feedback="A hidden portfolio with no expected return, high volatility and a five-year horizon: one or more of your "
       "figures is further from the true distribution than simulation error allows. Without drift, paths take years to "
       "regain a peak, and an episode still open at the horizon counts to the last day.")
def no_drift(s):
    matches(outlook(s, (0.0, 0.20, 1260, 4000), 20261209, "a hidden portfolio"), TRUTH["B"], 4000, "a hidden portfolio")


@check("Hidden check", hidden=True, category="numerical", concept="port.sharpe",
       feedback="A hidden low-volatility portfolio with a high return relative to its risk, over two years: one or more of "
       "your figures is further from the true distribution than simulation error allows. Check that the daily mean and "
       "standard deviation are scaled from annual figures as the brief says.")
def high_sharpe(s):
    matches(outlook(s, (0.08, 0.08, 504, 4000), 20261210, "a hidden portfolio"), TRUTH["C"], 4000, "a hidden portfolio")
