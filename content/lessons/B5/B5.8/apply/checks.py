import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

_level = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
RETURNS = _level.pct_change().dropna()
LOSSES = -RETURNS.to_numpy()
Q50 = 1 - 1 / (50 * 252)
FIELDS = {"threshold": "number", "n_exceed": "number", "xi": "number", "loss_50y": "number", "loss_50y_low": "number",
          "loss_50y_high": "number", "loss_50y_at_90": "number", "loss_50y_at_975": "number", "normal_50y": "number",
          "message": "text"}
# Bootstrap endpoints at the 95% threshold: mean and spread of the 5% and 95% endpoints of 200-resample bootstraps,
# over 100 seeds (content/datasets/generators/lesson_files/b5b/b5_8_bootstrap_reference.py)
BOOT_LOW, BOOT_LOW_SD = 0.04397, 0.00743
BOOT_HIGH, BOOT_HIGH_SD = 0.19586, 0.02036
# Student t(4) losses (scale 0.01, 20,000 days) at the 95% threshold: spread of the 99.9% VaR over 200 samples
T4_VAR_SD = 0.003165
# scipy's own genpareto.fit(y, floc=0) is a maximum likelihood fit accurate to about 1e-4: on the index it is within
# 7.2e-5 of the exact shape and 2.3e-4 (relative) of the exact one-in-fifty-year loss at every threshold from the 85%
# to the 98% quantile. The tolerances accept it, and stay far inside the estimates' standard errors.
FIT_REL, XI_TOL = 1e-3, 3e-4


def nll(xi, sigma, y):
    if sigma <= 0 or np.any(1 + xi * y / sigma <= 0):
        return np.inf
    return len(y) * np.log(sigma) + (1 + 1 / xi) * np.log1p(xi * y / sigma).sum()


def reference(losses, threshold, q):
    """Profile likelihood: sigma maximised for each xi, then xi."""
    x = np.asarray(losses, dtype=float)
    y = x[x > threshold] - threshold

    def profile(xi):
        low = np.log(-xi * y.max() * (1 + 1e-9)) if xi < 0 else np.log(y.mean() * 1e-3)
        r = optimize.minimize_scalar(lambda ls: nll(xi, np.exp(ls), y), bounds=(low, np.log(y.mean() * 1e3)),
                                     method="bounded", options={"xatol": 1e-14})
        return r.fun, np.exp(r.x)

    xi = optimize.minimize_scalar(lambda v: profile(v)[0], bounds=(-0.45, 1.5), method="bounded", options={"xatol": 1e-13}).x
    sigma = profile(xi)[1]
    var = threshold + sigma / xi * ((len(x) / len(y) * (1 - q)) ** (-xi) - 1)
    return {"var": var, "xi": xi, "sigma": sigma, "n_exceed": len(y)}


def fitted(s, losses, threshold, q, label):
    got = s.call("tail_loss", losses, threshold, q)
    expect.true(isinstance(got, dict) and {"var", "xi", "sigma", "n_exceed"} <= set(got),
                f"`tail_loss({label})` should return a dict with \"var\", \"xi\", \"sigma\" and \"n_exceed\", but it returned {short(got)}.")
    return got


U95 = float(np.quantile(LOSSES, 0.95))


@check("The index at the 95% threshold", concept="stat.peaks_over_threshold",
       feedback="Exceedances are the losses strictly above the threshold, minus the threshold. Fit the GPD by maximum "
       "likelihood with tight tolerances, and use n, the number of all losses, with the number of exceedances in the VaR.")
def index_95(s):
    got, want = fitted(s, LOSSES, U95, Q50, "index losses, 95% quantile, one in fifty years"), reference(LOSSES, U95, Q50)
    expect.equal(int(got["n_exceed"]), want["n_exceed"], what='tail_loss(...)["n_exceed"]')
    for key in ("xi", "sigma", "var"):
        expect.close(got[key], want[key], rel=FIT_REL, tol=XI_TOL if key == "xi" else 1e-9,
                     what=f'tail_loss(index losses, 95% quantile, one in fifty years)["{key}"]')


@check("A known tail is recovered", concept="stat.tail_index",
       feedback="On 20,000 days of Student t losses with 4 degrees of freedom, the 99.9% value at risk from the 95% "
       "threshold should land near the distribution's true quantile. Check the formula's n and N_u, and the direction "
       "of the losses.")
def known_tail(s):
    x = stats.t.rvs(4, size=20_000, random_state=np.random.default_rng(20261245)) * 0.01
    got = fitted(s, x, float(np.quantile(x, 0.95)), 0.999, "t(4) losses, 95% quantile, 0.999")
    expect.estimate(got["var"], stats.t.ppf(0.999, 4) * 0.01, T4_VAR_SD, what='tail_loss(t(4) losses, ...)["var"]')


@check("Strictly above the threshold", category="edge", concept="stat.peaks_over_threshold",
       feedback="When the threshold equals one of the losses, that loss is not an exceedance: keep only losses strictly "
       "greater than the threshold, so that every exceedance is positive.")
def strictly(s):
    threshold = float(np.sort(LOSSES)[-30])
    got = fitted(s, LOSSES, threshold, 0.999, "index losses, a threshold equal to a loss")
    expect.equal(int(got["n_exceed"]), 29, what='tail_loss(..., a threshold equal to a loss)["n_exceed"]')


@check("The bootstrap draws only from rng and reproduces", concept="se.reproducibility",
       feedback="Draw every resample from the `rng` argument, never from np.random's global functions.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="tail_loss_interval"), "`tail_loss_interval` draws from global random state instead of `rng`.")
    s.expect_reproducible("tail_loss_interval", LOSSES, U95, Q50, 20, 0.9)


@check("The bootstrap interval at the 95% threshold", concept="stat.bootstrap_ci",
       feedback="Resample the exceedances with replacement, as many as there are, refit, recompute the one-in-fifty-year "
       "loss, and take the percentile interval at the level you are given.")
def interval(s):
    got = s.call("tail_loss_interval", LOSSES, U95, Q50, 200, 0.9, rng=np.random.default_rng(20261246))
    expect.true(hasattr(got, "__len__") and len(got) == 2, f"`tail_loss_interval(...)` should return two numbers (low, high), but it returned {short(got)}.")
    expect.estimate(got[0], BOOT_LOW, BOOT_LOW_SD, what="tail_loss_interval(index, 95%, one in fifty years, 200, 0.9, rng)[0]")
    expect.estimate(got[1], BOOT_HIGH, BOOT_HIGH_SD, what="tail_loss_interval(index, 95%, one in fifty years, 200, 0.9, rng)[1]")


@check("FINDINGS reproduce at your threshold", concept="stat.tail_index",
       feedback="Every figure is refitted at the threshold you report: at least 15 exceedances, the shape and the "
       "one-in-fifty-year loss there, your own interval from 500 resamples and the stated seed, the two fixed thresholds, "
       "and the normal model's figure from the returns' mean and ddof=1 standard deviation.")
def findings(s):
    found = s.findings(FIELDS)
    threshold = float(found["threshold"])
    want = reference(LOSSES, threshold, Q50)
    expect.true(want["n_exceed"] >= 15, f'`FINDINGS["threshold"]` leaves only {want["n_exceed"]} exceedances; the brief asks for at least 15.')
    expect.equal(int(found["n_exceed"]), want["n_exceed"], what='FINDINGS["n_exceed"]')
    expect.close(found["xi"], want["xi"], rel=FIT_REL, tol=XI_TOL, what='FINDINGS["xi"]')
    expect.close(found["loss_50y"], want["var"], rel=FIT_REL, what='FINDINGS["loss_50y"]')
    low, high = s.call("tail_loss_interval", LOSSES, threshold, Q50, 500, 0.9, rng=np.random.default_rng(20261201))
    expect.close(found["loss_50y_low"], low, rel=1e-9, what='FINDINGS["loss_50y_low"]')
    expect.close(found["loss_50y_high"], high, rel=1e-9, what='FINDINGS["loss_50y_high"]')
    for key, q in (("loss_50y_at_90", 0.90), ("loss_50y_at_975", 0.975)):
        expect.close(found[key], reference(LOSSES, np.quantile(LOSSES, q), Q50)["var"], rel=FIT_REL, what=f'FINDINGS["{key}"]')
    normal = -(RETURNS.mean() + RETURNS.std(ddof=1) * stats.norm.ppf(1 - Q50))
    expect.close(found["normal_50y"], normal, rel=1e-6, what='FINDINGS["normal_50y"]')


@check("Nothing passed in is changed", category="quality", concept="stat.peaks_over_threshold",
       feedback="Select and shift into new arrays; never sort or overwrite the caller's losses.")
def no_mutation(s):
    s.expect_no_mutation("tail_loss", LOSSES.copy(), U95, 0.999)


@check("Hidden check", hidden=True, category="edge", concept="stat.peaks_over_threshold",
       feedback="A hidden case passes the losses as a pandas Series indexed by date, and as a plain list. Work on their "
       "values.")
def other_inputs(s):
    series = pd.Series(LOSSES, index=RETURNS.index)
    want = reference(LOSSES, U95, 0.999)
    for losses, label in ((series, "a Series of losses"), (LOSSES.tolist(), "a list of losses")):
        expect.close(fitted(s, losses, U95, 0.999, label)["var"], want["var"], rel=FIT_REL, what=f'tail_loss({label}, ...)["var"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.tail_index",
       feedback="On hidden losses with a thin, exponential tail the value at risk was wrong. The formula must work for a "
       "shape near zero (or negative): use the fitted shape as it comes, without forcing it positive.")
def thin_tail(s):
    x = np.random.default_rng(20261247).exponential(0.01, 5000)
    threshold = float(np.quantile(x, 0.9))
    want = reference(x, threshold, 0.999)
    expect.close(fitted(s, x, threshold, 0.999, "hidden losses")["var"], want["var"], rel=FIT_REL, what='tail_loss(hidden losses, ...)["var"]')
