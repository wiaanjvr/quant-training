import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_backtests = pd.read_csv("screen_backtests.csv").drop(columns="month")
_costs = pd.read_csv("screen_rules.csv").set_index("rule_id")["annual_cost"]
P40 = pd.Series(stats.ttest_1samp(_backtests, 0.0).pvalue, index=_backtests.columns)
FAMILIES = 4_000
M = 200


def found(s, p, alpha, label):
    got = s.call("discoveries", p, alpha)
    expect.true(isinstance(got, list) and all(isinstance(i, (int, np.integer)) for i in got),
                f"`discoveries({label})` should return a list of ints, but it returned {short(got)}.")
    expect.true(list(got) == sorted(got) and len(set(got)) == len(got),
                f"`discoveries({label})` should return sorted positions without repeats, but it returned {short(got)}.")
    return [int(i) for i in got]


def batches(s, n_real, real_mean, alpha, seed):
    """Run the player's procedure on FAMILIES batches of M p-values; return (family-wise error rate, share of real found)."""
    rng = np.random.default_rng(seed)
    fn = s.fn("discoveries")
    false_any, real_found = 0, 0
    for _ in range(FAMILIES):
        p = rng.random(M)
        if n_real:
            z = rng.normal(real_mean, 1.0, n_real)
            p[:n_real] = 2 * stats.norm.sf(np.abs(z))
        try:
            got = set(int(i) for i in fn(p, alpha))
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`discoveries` raised {type(exc).__name__} on a batch of {M} p-values: {exc}")
        false_any += any(i >= n_real for i in got)
        real_found += sum(1 for i in got if i < n_real)
    return false_any / FAMILIES, (real_found / (FAMILIES * n_real) if n_real else 0.0)


def controlled(rate, alpha, what):
    se = math.sqrt(alpha * (1 - alpha) / FAMILIES)
    expect.true(rate <= alpha + 4 * se, f"{what}: at least one false discovery in {rate:.1%} of {FAMILIES:,} batches, "
                f"more than the {alpha:.0%} promised.")


@check("A small batch by hand", concept="stat.multiple_testing",
       feedback="With four p-values and alpha 0.05, 0.0001 and 0.003 are small enough to survive a family-wise "
       "correction and 0.2 and 0.9 are not. Return their positions, sorted.")
def by_hand(s):
    expect.equal(found(s, [0.0001, 0.2, 0.003, 0.9], 0.05, "[0.0001, 0.2, 0.003, 0.9], 0.05"), [0, 2],
                 what="discoveries([0.0001, 0.2, 0.003, 0.9], 0.05)")


@check("Research's forty rules: nothing survives", concept="stat.multiple_testing",
       feedback="Forty tests, best p-value 0.021: a correction for forty tests asks for 0.00125 or less from the smallest.")
def forty(s):
    expect.equal(found(s, P40.to_numpy(), 0.05, "the forty p-values, 0.05"), [], what="discoveries(the forty p-values, 0.05)")


@check("Lists and arrays, nothing changed, and an empty batch", category="edge", concept="stat.multiple_testing",
       feedback="Accept a list or an array, leave it as it was, and return an empty list when there is nothing to test.")
def inputs(s):
    expect.equal(found(s, [0.0001, 0.2, 0.003, 0.9], 0.05, "a list"), found(s, np.array([0.0001, 0.2, 0.003, 0.9]), 0.05, "an array"),
                 what="discoveries(list) against discoveries(array)")
    s.expect_no_mutation("discoveries", np.array([0.04, 0.001, 0.5]), 0.05)
    expect.equal(found(s, [], 0.05, "[], 0.05"), [], what="discoveries([], 0.05)")


@check("FINDINGS: the forty rules, the best one after costs, and the record needed", concept="stat.economic_significance",
       feedback="Forty tests at 5% expect two false positives. The best rule is the one with the smallest p-value; its net "
       "edge is its mean monthly active return times 12 less its annual cost. The months come from a power calculation "
       "for a 2% edge and a 4% tracking error, converted to monthly figures.")
def findings(s):
    found_ = s.findings({"expected_false_positives": "number", "survivors": "number", "best_rule": tuple(P40.index),
                         "best_rule_net": "number", "months_needed": "number", "evidence_of_edge": "bool", "caveat": "text"})
    best = P40.idxmin()
    expect.close(found_["expected_false_positives"], 2.0, kind="closed_form", what='FINDINGS["expected_false_positives"]')
    expect.equal(int(found_["survivors"]), 0, what='FINDINGS["survivors"]')
    expect.equal(found_["best_rule"], best, what='FINDINGS["best_rule"]')
    expect.close(found_["best_rule_net"], _backtests[best].mean() * 12 - _costs[best], kind="closed_form", what='FINDINGS["best_rule_net"]')
    expect.true(370 <= found_["months_needed"] <= 385,
                f"`FINDINGS[\"months_needed\"]` is {found_['months_needed']}; for 80% power on an edge of 2% a year with 4% "
                "tracking error, a two-sided 5% test needs a little over thirty years of monthly data.")
    expect.true(not bool(found_["evidence_of_edge"]), "`FINDINGS[\"evidence_of_edge\"]`: does any rule survive the correction?")


@check("Hidden check", hidden=True, category="numerical", concept="stat.multiple_testing",
       feedback="A hidden case runs thousands of batches of two hundred p-values from hypotheses that are all false "
       "alarms. Your procedure declared at least one discovery in too many of them: with two hundred tests, a "
       "single-test threshold lets several through in almost every batch.")
def global_null(s):
    controlled(batches(s, 0, 0.0, 0.05, 20261271)[0], 0.05, "Two hundred true nulls")
    controlled(batches(s, 0, 0.0, 0.01, 20261272)[0], 0.01, "Two hundred true nulls at alpha 0.01")


@check("Hidden check", hidden=True, category="numerical", concept="stat.multiple_testing",
       feedback="A hidden case mixes ten very strong real effects into two hundred tests. Your procedure then let false "
       "discoveries through in too many batches: controlling the share of false discoveries is not the same as "
       "controlling the chance of any, and the brief asks for the second.")
def partial_null(s):
    controlled(batches(s, 10, 7.0, 0.05, 20261273)[0], 0.05, "Ten strong effects among two hundred")


@check("Hidden check", hidden=True, category="numerical", concept="stat.power",
       feedback="A hidden case mixes ten strong real effects into two hundred tests. Your procedure found too few of them: "
       "a correction that controls false discoveries must still let p-values far below alpha / m through.")
def finds_real(s):
    rate = batches(s, 10, 4.5, 0.05, 20261274)[1]
    expect.true(rate >= 0.6, f"Only {rate:.0%} of the strong real effects were found.")
