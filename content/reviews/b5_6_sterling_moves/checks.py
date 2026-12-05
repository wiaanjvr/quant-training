import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
GBP = _fx[_fx["currency"] == "GBP"].set_index("date")["usd_per_unit"].pct_change().dropna()


def rule(x):
    x = np.sort(np.asarray(x, dtype=float))
    q1, q3 = np.percentile(x, [25, 75])
    return 0.9 * min(np.sqrt(np.var(x, ddof=1)), (q3 - q1) / 1.34) * len(x) ** -0.2


@check("Silverman's bandwidth for sterling's daily moves", concept="stat.bandwidth",
       feedback="0.9 times the smaller of the sample standard deviation (ddof=1) and IQR / 1.34, times n^(-1/5).")
def bandwidth(s):
    expect.close(s.call("silverman_bandwidth", GBP.to_numpy()), rule(GBP), kind="closed_form", what="silverman_bandwidth(gbp)")


@check("The smaller scale wins", category="edge", concept="stat.bandwidth",
       feedback="For two separated clusters the standard deviation is the smaller scale; the rule takes whichever is smaller.")
def clusters(s):
    data = np.concatenate([np.linspace(-1.0, -0.9, 40), np.linspace(0.9, 1.0, 40)])
    expect.close(s.call("silverman_bandwidth", data), rule(data), kind="closed_form", what="silverman_bandwidth(two clusters)")


@check("The probability of a 1% fall", concept="stat.kde",
       feedback="Average the normal cdf of (threshold - observation) / h over the observations.")
def below(s):
    h = rule(GBP)
    want = stats.gaussian_kde(GBP.to_numpy(), bw_method=h / GBP.std(ddof=1)).integrate_box_1d(-np.inf, -0.01)
    expect.close(s.call("kde_below", GBP.to_numpy(), -0.01, h), want, rel=1e-9, what="kde_below(gbp, -0.01, h)")


@check("A single observation is one normal curve", category="edge", concept="stat.kde",
       feedback="With one observation the probability below a threshold is the normal cdf at (threshold - observation) / h.")
def single(s):
    expect.close(s.call("kde_below", [0.002], -0.001, 0.002), stats.norm.cdf(-1.5), rel=1e-9, what="kde_below([0.002], -0.001, 0.002)")


@check("The probability rises with the threshold", concept="stat.kde",
       feedback="A cdf is monotone: a higher threshold contains every lower threshold, so its KDE probability cannot fall.")
def monotone(s):
    h = rule(GBP)
    lower = s.call("kde_below", GBP.to_numpy(), -0.02, h)
    upper = s.call("kde_below", GBP.to_numpy(), 0.0, h)
    expect.true(0 <= lower <= upper <= 1, "The KDE probability should rise with the threshold and stay between zero and one.")


@check("Lists and Series are accepted", category="edge", concept="stat.kde",
       feedback="Convert the data to a new float array and use its values; a pandas index is not part of the density.")
def series(s):
    h = rule(GBP)
    want = s.call("kde_below", GBP.to_numpy(), -0.01, h)
    expect.close(s.call("kde_below", GBP, -0.01, h), want, rel=1e-12, what="kde_below(a Series, -0.01, h)")


@check("Inputs are not changed and both results are floats", category="quality", concept="stat.kde",
       feedback="Bandwidth and probability helpers should work on new arrays and return scalar floats.")
def inputs(s):
    data = np.array([-0.01, 0.0, 0.02, 0.03])
    h = s.call("silverman_bandwidth", data)
    p = s.call("kde_below", data, 0.0, h)
    expect.true(isinstance(h, (float, np.floating)) and isinstance(p, (float, np.floating)),
                "Both helpers should return floats.")
    s.expect_no_mutation("silverman_bandwidth", data.copy())
    s.expect_no_mutation("kde_below", data.copy(), 0.0, h)
