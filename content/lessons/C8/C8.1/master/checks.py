import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

TRIALS = pd.read_csv("broker_trials.csv")
FIELDS = {"headline_t": "number", "headline_p": "number", "headline_bonferroni_p": "number",
          "passing_unadjusted": "number", "expected_false_passes": "number", "survive_holm": "number",
          "detectable_ic": "number", "confirmatory": "bool",
          "verdict": ("evidence of a premium", "no reliable evidence", "evidence of no premium"), "next_step": "text"}


def reference(trials, alpha=0.05):
    """Row by row: t, p from scipy's t distribution, then Holm as a step-down loop over sorted p-values."""
    rows = []
    for _, r in trials.iterrows():
        t = r["mean_ic"] / (r["ic_sd"] / math.sqrt(r["months"]))
        rows.append((t, 2 * stats.t.sf(abs(t), r["months"] - 1)))
    out = pd.DataFrame(rows, columns=["t", "p"], index=trials.index)
    m = len(out)
    out["bonferroni"] = out["p"] <= alpha / m
    out["holm"] = False
    for k, label in enumerate(out["p"].sort_values(kind="stable").index):
        if out.at[label, "p"] > alpha / (m - k):
            break
        out.at[label, "holm"] = True
    return out


REF = reference(TRIALS)
HEAD = TRIALS.index[TRIALS["headline"]][0]
M = len(TRIALS)
DETECT = (stats.norm.ppf(1 - 0.05 / (2 * M)) + stats.norm.ppf(0.8)) * TRIALS.at[HEAD, "ic_sd"] / math.sqrt(TRIALS.at[HEAD, "months"])


def log_with(pvalues, months, seed):
    """A purpose-built log whose two-sided p-values are the given ones (t distribution, months - 1 df)."""
    rng = np.random.default_rng(seed)
    months = np.asarray(months, float)
    sd = rng.uniform(0.03, 0.07, len(pvalues))
    t = stats.t.isf(np.asarray(pvalues) / 2, months - 1) * rng.choice([-1, 1], len(pvalues))
    return pd.DataFrame({"variant": [f"v{i}" for i in range(len(pvalues))], "months": months,
                         "mean_ic": t * sd / np.sqrt(months), "ic_sd": sd})


def agree(s, trials, label, alpha=0.05):
    got = s.call("trial_table", trials, alpha=alpha)
    expect.true(isinstance(got, pd.DataFrame), f"`trial_table({label})` should return a DataFrame, but it returned {short(got)}.")
    missing = [c for c in ("t", "p", "bonferroni", "holm") if c not in got.columns]
    expect.true(not missing, f"`trial_table({label})` has no column {', '.join(missing)}.")
    expect.true(list(got.index) == list(trials.index), f"`trial_table({label})` should keep the index of the trials it was given.")
    ref = reference(trials, alpha)
    for label_ in trials.index:
        expect.close(got.at[label_, "t"], ref.at[label_, "t"], kind="closed_form", what=f"trial_table({label}).at[{label_!r}, 't']")
        expect.close(got.at[label_, "p"], ref.at[label_, "p"], rel=1e-7, tol=1e-15, what=f"trial_table({label}).at[{label_!r}, 'p']")
    for column in ("bonferroni", "holm"):
        wrong = [i for i in trials.index if bool(got.at[i, column]) != bool(ref.at[i, column])]
        expect.true(not wrong, f"`trial_table({label})[{column!r}]` disagrees for {len(wrong)} trial(s), for example "
                    f"the one at index {wrong[0]!r} if any." if wrong else "")


@check("t and p for every one of the broker's trials", concept="stat.null_alternative",
       feedback="t is the mean IC over ic_sd / sqrt(months); p is two-sided on months - 1 degrees of freedom.")
def broker_table(s):
    agree(s, TRIALS, "trials")


@check("FINDINGS: the headline on its own and after the forty", concept="stat.multiple_testing",
       feedback="The headline's t and p as in the table; its Bonferroni p-value is p times the number of trials, capped at 1.")
def headline(s):
    f = s.findings(FIELDS)
    expect.close(f["headline_t"], REF.at[HEAD, "t"], kind="numerical", what='FINDINGS["headline_t"]')
    expect.close(f["headline_p"], REF.at[HEAD, "p"], rel=1e-6, what='FINDINGS["headline_p"]')
    expect.close(f["headline_bonferroni_p"], min(1.0, M * REF.at[HEAD, "p"]), rel=1e-6, what='FINDINGS["headline_bonferroni_p"]')


@check("FINDINGS: what luck alone would produce, and what survives", concept="qr.preregistration",
       feedback="Count the trials with p below 5%; if none had a premium, each would pass with probability 5%, so expect "
       "5% of the trials to pass. Then count the survivors of Holm's procedure.")
def counts(s):
    f = s.findings(FIELDS)
    expect.equal(f["passing_unadjusted"], int((REF["p"] < 0.05).sum()), what='FINDINGS["passing_unadjusted"]')
    expect.close(f["expected_false_passes"], 0.05 * M, kind="closed_form", what='FINDINGS["expected_false_passes"]')
    expect.equal(f["survive_holm"], int(REF["holm"].sum()), what='FINDINGS["survive_holm"]')


@check("FINDINGS: what the headline's sample could have found", concept="stat.power",
       feedback="(hurdle for all the trials + z at 80%) times the headline's IC standard deviation over the square root of "
       "its months; two-sided Bonferroni hurdle, normal distribution.")
def power(s):
    f = s.findings(FIELDS)
    expect.close(f["detectable_ic"], DETECT, kind="numerical", what='FINDINGS["detectable_ic"]')


@check("The conclusions follow from the evidence", concept="qr.research_hypothesis",
       feedback="A result picked after a search is not a confirmatory test. With nothing beyond luck and a test that "
       "could not see small effects, the evidence points neither way.")
def conclusions(s):
    f = s.findings(FIELDS)
    expect.true(not f["confirmatory"], '`FINDINGS["confirmatory"]`: the headline was chosen from forty tries after they were run.')
    expect.true(f["verdict"] == "no reliable evidence",
                f'`FINDINGS["verdict"]` is {f["verdict"]!r}. Nothing survives the correction for forty tries, and the sample '
                "could not have found an IC below about 0.03, so neither a premium nor its absence is shown.")


@check("report.md: findings and limitations, with the figures", concept="qr.preregistration",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the headline's t, its Bonferroni p-value and the detectable IC from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the headline's t": REF.at[HEAD, "t"],
                               "its Bonferroni p-value": min(1.0, M * REF.at[HEAD, "p"]), "the detectable IC": DETECT})


@check("Nothing passed in is changed", category="quality", concept="stat.multiple_testing",
       feedback="Build the table in new arrays or a new DataFrame; never add columns to the caller's trials.")
def no_mutation(s):
    s.expect_no_mutation("trial_table", TRIALS.copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.multiple_testing",
       feedback="A hidden check uses logs in which Holm's procedure finds more than Bonferroni does, and in which a later "
       "p-value would pass its own threshold: compare the k-th smallest p-value with alpha / (m - k + 1) and stop at the "
       "first that fails; nothing after it is significant.")
def holm_beats_bonferroni(s):
    log = log_with([0.001, 0.0118, 0.03, 0.2, 0.5], [48, 48, 48, 48, 48], 20261206)
    log.index = ["a", "b", "c", "d", "e"]
    agree(s, log, "a five-trial log")
    later = log_with([0.022, 0.004, 0.6, 0.024, 0.02], [48, 48, 48, 48, 48], 20261205)
    agree(s, later, "a log whose fourth p-value would pass if Holm did not stop")


@check("Hidden check", hidden=True, category="edge", concept="stat.null_alternative",
       feedback="A hidden check passes trials with different numbers of months, an unsorted index and another overall "
       "level: each row uses its own degrees of freedom, and every threshold uses the `alpha` argument.")
def mixed(s):
    log = log_with([0.004, 0.02, 0.0005, 0.3, 0.07, 0.011], [24, 120, 36, 60, 90, 18], 20261207)
    log.index = [17, 3, 42, 8, 25, 11]
    agree(s, log, "a log with mixed months", alpha=0.10)
