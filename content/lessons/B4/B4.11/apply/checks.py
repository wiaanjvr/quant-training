import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

RECORD = pd.read_csv("kittiwake_record.csv")
A_KEYS = {"estimate", "standard_error", "prior_weight", "posterior_mean", "posterior_sd", "low", "high", "prob_above_fee"}
H_KEYS = {"hits", "months", "posterior_mean", "low", "high", "prob_above_half"}


def reference(record, m0, tau, fee, level):
    a = (record["fund_return"] - record["benchmark_return"]).to_numpy(float)
    x = 12 * a.mean()
    s = a.std(ddof=1) * math.sqrt(12) / math.sqrt(len(a) / 12)
    k = tau**2 / (tau**2 + s**2)
    mean, sd = m0 + k * (x - m0), math.sqrt((1 - k) * tau**2)
    z = stats.norm.ppf((1 + level) / 2)
    return {"estimate": x, "standard_error": s, "prior_weight": 1 - k, "posterior_mean": mean, "posterior_sd": sd,
            "low": mean - z * sd, "high": mean + z * sd, "prob_above_fee": 0.5 * math.erfc((fee - mean) / (sd * math.sqrt(2)))}


def other_record():
    rng = np.random.default_rng(20261361)
    bench = rng.normal(0.006, 0.04, 30)
    fund = bench + rng.normal(0.001, 0.012, 30)
    fund[4] = bench[4]
    return pd.DataFrame({"month": [f"m{i}" for i in range(30)], "fund_return": fund, "benchmark_return": bench})


def posterior(s, record, args, label):
    got = s.call("alpha_posterior", record, *args)
    expect.true(isinstance(got, dict) and set(got) == A_KEYS, f"`alpha_posterior({label})` should return a dict with the keys {sorted(A_KEYS)}, but it returned {short(got)}.")
    return got


def agree(got, want, label):
    for key in sorted(A_KEYS):
        expect.close(got[key], want[key], kind="numerical", what=f'alpha_posterior({label})["{key}"]')


@check("Kittiwake under Eleanor's prior", concept="stat.prior_posterior",
       feedback="The estimate is 12 times the mean monthly active return; its standard error is the tracking error over "
       "the square root of one year. The posterior mean is about 0.0142, with 92% of the weight on the prior.")
def kittiwake(s):
    agree(posterior(s, RECORD, (0.0, 0.02, 0.015, 0.95), "record, 0, 0.02, 0.015, 0.95"), reference(RECORD, 0.0, 0.02, 0.015, 0.95), "kittiwake")


@check("Another record, another prior and level", category="edge", concept="stat.shrinkage",
       feedback="Use the record's own length for the years, and the prior mean, standard deviation, fee and level you are "
       "given: thirty months with a prior centred at 0.005 and a 90% interval.")
def other(s):
    rec = other_record()
    agree(posterior(s, rec, (0.005, 0.015, 0.01, 0.90), "thirty months, 0.005, 0.015, 0.01, 0.90"), reference(rec, 0.005, 0.015, 0.01, 0.90), "thirty months")


@check("With a vague prior, the credible interval is the data's own", category="edge", concept="stat.credible_intervals",
       feedback="When the prior's standard deviation is enormous it carries no information: the posterior is centred on the "
       "estimate with the estimate's standard error, and the credible interval matches the normal confidence interval "
       "from the data alone. With Eleanor's prior they differ because the prior is information.")
def vague(s):
    got = posterior(s, RECORD, (0.0, 1e4, 0.015, 0.95), "record, 0, 1e4, 0.015, 0.95")
    x, se = 12 * (RECORD["fund_return"] - RECORD["benchmark_return"]).mean(), reference(RECORD, 0, 0.02, 0.015, 0.95)["standard_error"]
    expect.close(got["low"], x - 1.959963984540054 * se, rel=1e-6, what='alpha_posterior(record, 0, 1e4, ...)["low"]')
    expect.close(got["high"], x + 1.959963984540054 * se, rel=1e-6, what='alpha_posterior(record, 0, 1e4, ...)["high"]')


@check("The hit rate", concept="stat.conjugate_updating",
       feedback="Count the months the fund beat its benchmark (strictly), add them to the prior's first parameter and the "
       "other months to its second, and read the mean, the equal-tailed interval and the probability above a half "
       "from that Beta distribution.")
def hit_rate(s):
    got = s.call("hit_rate_posterior", RECORD, 10, 10, 0.95)
    expect.true(isinstance(got, dict) and set(got) == H_KEYS, f"`hit_rate_posterior(record, 10, 10, 0.95)` should return a dict with the keys {sorted(H_KEYS)}, but it returned {short(got)}.")
    expect.equal(int(got["hits"]), 11, what='hit_rate_posterior(record, 10, 10, 0.95)["hits"]')
    expect.close(got["posterior_mean"], 21 / 32, kind="closed_form", what='hit_rate_posterior(...)["posterior_mean"]')
    low, high = stats.beta.interval(0.95, 21, 11)
    expect.close(got["low"], low, kind="numerical", what='hit_rate_posterior(...)["low"]')
    expect.close(got["high"], high, kind="numerical", what='hit_rate_posterior(...)["high"]')
    expect.close(got["prob_above_half"], stats.beta.sf(0.5, 21, 11), kind="numerical", what='hit_rate_posterior(...)["prob_above_half"]')


@check("A tie is not a hit", category="edge", concept="stat.conjugate_updating",
       feedback="A month in which the fund exactly matches its benchmark did not beat it: count strictly greater returns only.")
def ties(s):
    rec = other_record()
    got = s.call("hit_rate_posterior", rec, 1, 1, 0.9)
    hits = int((rec["fund_return"] > rec["benchmark_return"]).sum())
    expect.equal(int(got["hits"]), hits, what='hit_rate_posterior(thirty months, 1, 1, 0.9)["hits"]')
    expect.close(got["posterior_mean"], (1 + hits) / 32, kind="closed_form", what='hit_rate_posterior(thirty months, 1, 1, 0.9)["posterior_mean"]')


@check("How much the answer owes to the prior", concept="stat.shrinkage",
       feedback="One row per prior standard deviation, in the order given, each with prior mean 0: the posterior mean and "
       "the probability of beating the fee. Halving the prior's spread roughly quarters Kittiwake's posterior mean.")
def sensitivity(s):
    got = s.call("prior_sensitivity", RECORD, [0.01, 0.02, 0.04], 0.015)
    expect.true(isinstance(got, pd.DataFrame), f"`prior_sensitivity(record, [0.01, 0.02, 0.04], 0.015)` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.index) == [0.01, 0.02, 0.04] and set(got.columns) == {"posterior_mean", "prob_above_fee"},
                "The table should be indexed by 0.01, 0.02, 0.04 with the columns posterior_mean and prob_above_fee.")
    for tau in (0.01, 0.02, 0.04):
        want = reference(RECORD, 0.0, tau, 0.015, 0.95)
        expect.close(got.loc[tau, "posterior_mean"], want["posterior_mean"], kind="numerical", what=f'prior_sensitivity(...).loc[{tau}, "posterior_mean"]')
        expect.close(got.loc[tau, "prob_above_fee"], want["prob_above_fee"], kind="numerical", what=f'prior_sensitivity(...).loc[{tau}, "prob_above_fee"]')


@check("The record is not changed", category="quality", concept="stat.prior_posterior",
       feedback="Compute the active returns into a new Series; never add a column to the caller's record.")
def no_mutation(s):
    s.expect_no_mutation("alpha_posterior", RECORD.copy(), 0.0, 0.02, 0.015, 0.95)
    s.expect_no_mutation("hit_rate_posterior", RECORD.copy(), 10, 10, 0.95)
