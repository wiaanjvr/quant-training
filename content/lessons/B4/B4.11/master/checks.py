import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

WATCH = pd.read_csv("watch_list.csv").set_index("fund")
FIELDS = {"top_by_record": "text", "top_by_evidence": "text", "kittiwake_probability": "number",
          "funds_likely_worth_fee": "number", "robust_to_prior": "bool", "caveat": "text"}


def reference(x, te, months, fee, tau):
    """Bayes' theorem on a fine grid of true alphas: prior density times likelihood, normalised."""
    s = te / math.sqrt(months / 12)
    centre = tau**2 / (tau**2 + s**2) * x
    width = math.sqrt(tau**2 * s**2 / (tau**2 + s**2))
    grid = np.linspace(centre - 12 * width, centre + 12 * width, 200_001)
    w = stats.norm.pdf(grid, 0, tau) * stats.norm.pdf(x, grid, s)
    return float(w[grid > fee].sum() / w.sum())


def prob(s, args, label):
    got = s.call("prob_beats_fee", *args)
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool) and 0 <= float(got) <= 1,
                f"`prob_beats_fee({label})` should return a probability, but it returned {short(got)}.")
    return float(got)


def simulated(seed, n, tau):
    rng = np.random.default_rng(seed)
    alpha = rng.normal(0, tau, n)
    months = rng.choice([12, 24, 36, 60, 120], n)
    te = rng.uniform(0.02, 0.09, n)
    fee = rng.uniform(0.005, 0.016, n)
    return alpha, rng.normal(alpha, te / np.sqrt(months / 12)), te, months, fee


def probabilities(s, x, te, months, fee, tau):
    fn = s.fn("prob_beats_fee")
    out = np.empty(len(x))
    for i in range(len(x)):
        try:
            out[i] = float(fn(float(x[i]), float(te[i]), int(months[i]), float(fee[i]), tau))
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`prob_beats_fee` raised {type(exc).__name__} on a simulated fund: {exc}")
    return out


@check("Kittiwake and Sanderling", concept="stat.shrinkage",
       feedback="Combine the prior N(0, prior_sd^2) with the record's mean, whose standard error is the tracking error "
       "over the square root of the years, and take the posterior probability above the fee: about 0.48 for Kittiwake "
       "and 0.82 for Sanderling.")
def two_funds(s):
    for fund in ("Kittiwake Global Opportunities", "Sanderling Quality Growth"):
        row = WATCH.loc[fund]
        args = (row["mean_active"], row["tracking_error"], int(row["months"]), row["fee"], 0.02)
        expect.close(prob(s, args, fund), reference(*args), tol=0.003, what=f"prob_beats_fee({fund})")


@check("A very wide prior leaves the record to speak for itself", category="edge", concept="stat.prior_posterior",
       feedback="With a prior standard deviation of 10 the prior says almost nothing, and the probability is the one the "
       "record alone implies: the normal tail above the fee around the record's mean, with the record's standard error.")
def vague(s):
    got = prob(s, (0.04, 0.05, 36, 0.01, 10.0), "0.04, 0.05, 36, 0.01, 10")
    se = 0.05 / math.sqrt(3)
    expect.close(got, stats.norm.sf(0.01, 0.04, se), tol=0.003, what="prob_beats_fee(0.04, 0.05, 36, 0.01, 10)")


@check("More of the same record means more conviction", category="edge", concept="stat.shrinkage",
       feedback="The same mean and tracking error over a longer record is more precise evidence, so the probability moves "
       "away from what the prior alone says and towards what the record says.")
def longer(s):
    ps = [prob(s, (0.03, 0.04, m, 0.01, 0.02), f"0.03, 0.04, {m}, 0.01, 0.02") for m in (12, 36, 120)]
    expect.true(ps[0] < ps[1] < ps[2], f"Probabilities for 12, 36 and 120 months were {[round(p, 3) for p in ps]}; they should rise.")


@check("FINDINGS: the watch list ranked", concept="stat.shrinkage",
       feedback="Apply your function to every fund with a prior standard deviation of 0.02; the top fund by evidence is "
       "the one with the highest probability, and robustness means the same leader with 0.01 and 0.04.")
def findings(s):
    found = s.findings(FIELDS, min_words=1)
    expect.true(len(found["caveat"].split()) >= 12, '`FINDINGS["caveat"]` should be a sentence or two in your own words (at least 12 words).')
    mine = {fund: prob(s, (r["mean_active"], r["tracking_error"], int(r["months"]), r["fee"], 0.02), fund) for fund, r in WATCH.iterrows()}
    expect.equal(found["top_by_record"], WATCH["mean_active"].idxmax(), what='FINDINGS["top_by_record"]')
    expect.equal(found["top_by_evidence"], max(mine, key=mine.get), what='FINDINGS["top_by_evidence"]')
    expect.close(found["kittiwake_probability"], mine["Kittiwake Global Opportunities"], tol=1e-9, what='FINDINGS["kittiwake_probability"]')
    expect.equal(int(found["funds_likely_worth_fee"]), sum(p > 0.5 for p in mine.values()), what='FINDINGS["funds_likely_worth_fee"]')
    leaders = set()
    for tau in (0.01, 0.02, 0.04):
        ps = {fund: prob(s, (r["mean_active"], r["tracking_error"], int(r["months"]), r["fee"], tau), fund) for fund, r in WATCH.iterrows()}
        leaders.add(max(ps, key=ps.get))
    expect.true(bool(found["robust_to_prior"]) == (len(leaders) == 1), '`FINDINGS["robust_to_prior"]` does not match the leaders your function gives under the three priors.')


@check("Hidden check", hidden=True, category="numerical", concept="stat.prior_posterior",
       feedback="A hidden case simulates thousands of funds whose true alphas were drawn from the prior, with records of one "
       "to ten years. Your probabilities do not add up to the number of funds that truly beat their fees: they are not "
       "conditioned on the prior, or the record's standard error does not shrink with its length.")
def calibrated(s):
    alpha, x, te, months, fee = simulated(20261371, 3000, 0.02)
    p = probabilities(s, x, te, months, fee, 0.02)
    hits = (alpha > fee).astype(float)
    expect.estimate(hits.sum(), p.sum(), math.sqrt((p * (1 - p)).sum()), what="the number of simulated funds that beat their fee, against the sum of your probabilities")


@check("Hidden check", hidden=True, category="numerical", concept="stat.shrinkage",
       feedback="A hidden case looks only at the simulated funds you rated most likely to beat their fees. Far fewer of them "
       "did than your probabilities said: short, lucky records were taken at face value instead of being shrunk towards "
       "the prior in proportion to their noise.")
def confident(s):
    alpha, x, te, months, fee = simulated(20261373, 3000, 0.02)
    p = probabilities(s, x, te, months, fee, 0.02)
    high = p >= 0.7
    expect.true(high.sum() >= 20, f"Only {int(high.sum())} simulated funds were given 70% or more; a calibrated function gives about 200.")
    hits = (alpha[high] > fee[high]).astype(float)
    expect.estimate(hits.sum(), p[high].sum(), math.sqrt((p[high] * (1 - p[high])).sum()), what="the funds given 70% or more that beat their fee, against your probabilities for them")


@check("Hidden check", hidden=True, category="numerical", concept="stat.prior_posterior",
       feedback="A hidden case draws the simulated funds' alphas from a tighter prior, with a standard deviation of 0.01, and "
       "passes that prior to your function. The probabilities were not calibrated: use the `prior_sd` you are given.")
def other_prior(s):
    alpha, x, te, months, fee = simulated(20261372, 3000, 0.01)
    p = probabilities(s, x, te, months, fee, 0.01)
    hits = (alpha > fee).astype(float)
    expect.estimate(hits.sum(), p.sum(), math.sqrt((p * (1 - p)).sum()), what="the number of simulated funds that beat their fee under the tighter prior")
