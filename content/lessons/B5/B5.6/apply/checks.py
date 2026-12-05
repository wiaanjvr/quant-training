import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, special, stats

from qcheck import check, expect, short

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_h = pd.read_csv("holdings.csv")
_b = _h[_h["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
_w = _b / _b.sum()
OKAFOR_SERIES = _p.pivot(index="date", columns="ticker", values="close")[_w.index].pct_change().dropna() @ _w
OKAFOR = OKAFOR_SERIES.to_numpy()
GRID = np.linspace(0.0005, 0.006, 111)
FIELDS = {"silverman_h": "number", "cv_h": "number", "p_worse_2pct": "number", "quantile_1pct": "number",
          "empirical_p_worse_2pct": "number", "smoother_than_silverman": "bool", "note": "text"}


def loo(data, h):
    """Independent route, in log space: log-sum-exp of the log kernel values over the other observations."""
    x = np.asarray(data, dtype=float)
    n = len(x)
    logk = -0.5 * ((x[:, None] - x[None, :]) / h) ** 2
    np.fill_diagonal(logk, -np.inf)
    return float((special.logsumexp(logk, axis=1) - math.log((n - 1) * h * math.sqrt(2 * math.pi))).sum())


def best(data, candidates):
    scores = [loo(data, h) for h in candidates]
    return float(candidates[int(np.argmax(scores))])


CV_H = best(OKAFOR, GRID)


@check("The leave-one-out log-likelihood of the Okafor returns", concept="stat.bandwidth",
       feedback="For each observation, the KDE built from all the other observations, evaluated at it; then the sum "
       "of the logs. Remove each observation's own bump and divide by n - 1, not n.")
def okafor_loo(s):
    for h in (0.001, 0.0021, 0.0032, 0.005):
        expect.close(s.call("loo_log_likelihood", OKAFOR, h), loo(OKAFOR, h), rel=1e-9, what=f"loo_log_likelihood(okafor, {h})")


@check("Three points worked by hand", concept="stat.kde",
       feedback="With data 0, 1 and 3 and bandwidth 1, the left-out density at 0 is (phi(1) + phi(3)) / 2, at 1 it is "
       "(phi(1) + phi(2)) / 2 and at 3 it is (phi(3) + phi(2)) / 2, where phi is the standard normal density.")
def by_hand(s):
    phi = stats.norm.pdf
    want = math.log((phi(1) + phi(3)) / 2) + math.log((phi(1) + phi(2)) / 2) + math.log((phi(3) + phi(2)) / 2)
    expect.close(s.call("loo_log_likelihood", [0.0, 1.0, 3.0], 1.0), want, kind="closed_form", what="loo_log_likelihood([0.0, 1.0, 3.0], 1.0)")


@check("The data's choice for the Okafor returns", concept="stat.bandwidth",
       feedback="Score every candidate by its leave-one-out log-likelihood and return the candidate itself with the "
       "highest score.")
def okafor_choice(s):
    got = s.call("choose_bandwidth", OKAFOR, GRID)
    expect.close(got, CV_H, kind="closed_form", what="choose_bandwidth(okafor, np.linspace(0.0005, 0.006, 111))")


@check("Candidates in any order", category="edge", concept="stat.bandwidth",
       feedback="Return the value of the best candidate, not its position, and do not assume the candidates are sorted.")
def any_order(s):
    shuffled = [0.004, 0.0005, 0.0032, 0.006, 0.001, 0.002]
    expect.close(s.call("choose_bandwidth", OKAFOR, shuffled), best(OKAFOR, np.array(shuffled)), kind="closed_form",
                 what=f"choose_bandwidth(okafor, {shuffled})")


@check("A chart of the KDE", concept="ds.seaborn_distributions",
       feedback="Draw the KDE at the chosen bandwidth with matplotlib or seaborn: a curve (or a filled area) on a "
       "figure, with a title that says what it shows.")
def chart(s):
    figures = [plt.figure(n) for n in plt.get_fignums()]
    expect.true(figures, "I found no figure. Draw the KDE with matplotlib or seaborn.")
    axes = [ax for fig in figures for ax in fig.axes]
    expect.true(any(ax.lines or ax.collections for ax in axes), "The figure has no curve or filled area on it. Plot the KDE's density on a grid.")


@check("FINDINGS reproduce", concept="stat.kde",
       feedback="Each figure comes from the Okafor returns: Silverman's rule, the cross-validated choice from the stated "
       "candidates, and the KDE's probability and 1% quantile at the chosen bandwidth, beside the raw share of days.")
def findings(s):
    found = s.findings(FIELDS)
    iqr = np.quantile(OKAFOR, 0.75) - np.quantile(OKAFOR, 0.25)
    rule = 0.9 * min(OKAFOR.std(ddof=1), iqr / 1.34) * len(OKAFOR) ** -0.2
    k = stats.gaussian_kde(OKAFOR, bw_method=CV_H / OKAFOR.std(ddof=1))
    expect.close(found["silverman_h"], rule, kind="closed_form", what='FINDINGS["silverman_h"]')
    expect.close(found["cv_h"], CV_H, kind="closed_form", what='FINDINGS["cv_h"]')
    expect.close(found["p_worse_2pct"], k.integrate_box_1d(-np.inf, -0.02), rel=1e-6, what='FINDINGS["p_worse_2pct"]')
    want_q = optimize.brentq(lambda v: k.integrate_box_1d(-np.inf, v) - 0.01, -1, 1, xtol=1e-14)
    expect.close(found["quantile_1pct"], want_q, tol=1e-6, what='FINDINGS["quantile_1pct"]')
    expect.close(found["empirical_p_worse_2pct"], np.mean(OKAFOR < -0.02), kind="closed_form", what='FINDINGS["empirical_p_worse_2pct"]')
    expect.true(bool(found["smoother_than_silverman"]) == (CV_H > rule),
                '`FINDINGS["smoother_than_silverman"]` should say whether the chosen bandwidth is larger than Silverman\'s.')


@check("Nothing passed in is changed", category="quality", concept="stat.kde",
       feedback="Work on a new float array; never sort, centre or overwrite the caller's data or candidates.")
def no_mutation(s):
    s.expect_no_mutation("loo_log_likelihood", OKAFOR[:200].copy(), 0.002)
    s.expect_no_mutation("choose_bandwidth", OKAFOR[:200].copy(), np.array([0.004, 0.001, 0.002]))


@check("Hidden check", hidden=True, category="correctness", concept="stat.bandwidth",
       feedback="On other data the choice was wrong. The criterion must leave each observation out of its own density: "
       "with it left in, the score rewards ever smaller bandwidths and the smallest candidate always wins.")
def other_data(s):
    rng = np.random.default_rng(20261211)
    data = np.concatenate([rng.standard_t(3, 300) * 0.01, rng.normal(0.02, 0.004, 60)])
    candidates = np.linspace(0.0005, 0.01, 40)
    expect.close(s.call("choose_bandwidth", data, candidates), best(data, candidates), kind="closed_form",
                 what="choose_bandwidth(hidden data, hidden candidates)")


@check("Hidden check", hidden=True, category="edge", concept="stat.kde",
       feedback="A hidden case passes the returns as a pandas Series indexed by date, and the candidates as a plain "
       "list. Convert both to arrays before working with positions.")
def series_input(s):
    data = OKAFOR_SERIES.iloc[100:400]
    expect.close(s.call("loo_log_likelihood", data, 0.003), loo(data.to_numpy(), 0.003), rel=1e-9,
                 what="loo_log_likelihood(a Series of returns, 0.003)")
    candidates = [0.006, 0.002, 0.003, 0.0045]
    expect.close(s.call("choose_bandwidth", data, candidates), best(data.to_numpy(), np.array(candidates)), kind="closed_form",
                 what="choose_bandwidth(a Series of returns, a list)")


@check("Hidden check", hidden=True, category="numerical", concept="stat.bandwidth",
       feedback="A leave-one-out score must be computed in log space. Very small bandwidths make the relevant density "
       "too small for ordinary floating-point exponentiation, even though its logarithm is finite.")
def log_space(s):
    data = np.array([-0.03, -0.029, 0.02, 0.021, 0.022])
    h = 1e-8
    logk = -0.5 * ((data[:, None] - data[None, :]) / h) ** 2
    logk -= math.log(h * math.sqrt(2 * math.pi))
    np.fill_diagonal(logk, -np.inf)
    want = float((special.logsumexp(logk, axis=1) - math.log(len(data) - 1)).sum())
    expect.close(s.call("loo_log_likelihood", data, h), want, rel=1e-12, tol=1e-9,
                 what="loo_log_likelihood(a separated sample, h=1e-8)")
