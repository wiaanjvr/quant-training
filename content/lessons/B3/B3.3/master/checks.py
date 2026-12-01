import math

from qcheck import check, expect, short

TESTS = {
    "receivables": (0.60, 0.10),
    "capitalisation": (0.45, 0.12),
    "one_off_gain": (0.35, 0.06),
    "auditor_change": (0.15, 0.02),
}
BRIGHTWATER = {"receivables": True, "capitalisation": True, "one_off_gain": True, "auditor_change": False}
PRIOR = 0.02


def reference(prior, results, tests):
    """Bayes' theorem directly: P(results | misstated) and P(results | sound) as products, no odds."""
    if_bad, if_ok = 1.0, 1.0
    for name, fired in results.items():
        s, f = tests[name]
        if_bad *= s if fired else 1 - s
        if_ok *= f if fired else 1 - f
    return round(if_bad * prior / (if_bad * prior + if_ok * (1 - prior)), 13)


def reference_count(prior, s, f, target):
    """Closed form: the smallest n with prior odds times (s / f) ** n at or above the target odds."""
    if prior >= target:
        return 0
    needed = math.log((target / (1 - target)) / (prior / (1 - prior))) / math.log(s / f)
    return math.ceil(needed - 1e-12)


@check("Likelihood ratios for a test that fired and one that did not", concept="prob.odds_updating",
       feedback="A result's likelihood ratio is P(result | misstated) / P(result | sound). If the test did not fire, "
       "those are one minus the sensitivity and one minus the false-positive rate.")
def ratios(s):
    expect.close(s.call("likelihood_ratio", True, 0.60, 0.10), 6.0, kind="closed_form", what="likelihood_ratio(True, 0.60, 0.10)")
    expect.close(s.call("likelihood_ratio", False, 0.60, 0.10), 0.4 / 0.9, kind="closed_form", what="likelihood_ratio(False, 0.60, 0.10)")


@check("Brightwater's four results", concept="prob.bayes",
       feedback="Convert the 2% prior to odds, multiply by the ratio of every result, including the test that did "
       "not fire, and convert back to a probability.")
def brightwater(s):
    expect.close(s.call("posterior_after", PRIOR, BRIGHTWATER, TESTS), reference(PRIOR, BRIGHTWATER, TESTS),
                 kind="closed_form", what="posterior_after(0.02, BRIGHTWATER, TESTS)")


@check("A clean result lowers the probability", concept="prob.odds_updating",
       feedback="A test that did not fire has a likelihood ratio below 1 whenever it fires more often on misstated "
       "accounts than on sound ones, so it is evidence against.")
def clean_result(s):
    alone = s.call("posterior_after", PRIOR, {"auditor_change": False}, TESTS)
    expect.close(alone, reference(PRIOR, {"auditor_change": False}, TESTS), kind="closed_form",
                 what='posterior_after(0.02, {"auditor_change": False}, TESTS)')
    expect.true(alone < PRIOR, "A clean auditor_change result should lower the probability below the prior.")


@check("Order does not matter, and tests that were not run count for nothing", concept="prob.odds_updating",
       feedback="Multiplication does not care about order. A test missing from `results` was not run: it contributes "
       "no ratio at all, which is different from a test that ran and did not fire.")
def order(s):
    reordered = dict(reversed(list(BRIGHTWATER.items())))
    expect.close(s.call("posterior_after", PRIOR, reordered, TESTS), reference(PRIOR, BRIGHTWATER, TESTS),
                 kind="closed_form", what="posterior_after(0.02, results in reverse order, TESTS)")
    expect.close(s.call("posterior_after", PRIOR, {}, TESTS), PRIOR, kind="closed_form", what="posterior_after(0.02, {}, TESTS)")
    two = {"receivables": True, "one_off_gain": True}
    expect.close(s.call("posterior_after", PRIOR, two, TESTS), reference(PRIOR, two, TESTS), kind="closed_form",
                 what="posterior_after(0.02, two results, TESTS)")


@check("tests_to_reach: three receivables-type tests take 2% past even odds", concept="prob.base_rates",
       feedback="Each firing test multiplies the odds by sensitivity / false-positive rate. Count the multiplications "
       "needed before the probability reaches the target: 2% is odds of 1 to 49, and each test multiplies by 6.")
def to_reach(s):
    expect.equal(s.call("tests_to_reach", PRIOR, 0.60, 0.10, 0.5), reference_count(PRIOR, 0.60, 0.10, 0.5),
                 what="tests_to_reach(0.02, 0.60, 0.10, 0.5)")
    expect.equal(s.call("tests_to_reach", PRIOR, 0.60, 0.10, 0.9), reference_count(PRIOR, 0.60, 0.10, 0.9),
                 what="tests_to_reach(0.02, 0.60, 0.10, 0.9)")


@check("Hidden check", hidden=True, category="edge", concept="prob.bayes",
       feedback="A hidden case starts from a prior of exactly 0 and exactly 1. Certainty cannot be moved by any "
       "evidence: return it unchanged rather than dividing by zero.")
def certainty(s):
    expect.close(s.call("posterior_after", 0.0, BRIGHTWATER, TESTS), 0.0, kind="closed_form", what="prior 0")
    expect.close(s.call("posterior_after", 1.0, {"receivables": False}, TESTS), 1.0, kind="closed_form", what="prior 1")


@check("Hidden check", hidden=True, category="edge", concept="prob.odds_updating",
       feedback="A hidden case passes a result for a test with no rates in `tests`; that must raise ValueError. "
       "Another includes a test that fires equally often on sound and misstated accounts, which carries no "
       "evidence and must leave the probability unchanged.")
def unknown_and_useless(s):
    expect.raises(ValueError, s.fn("posterior_after"), PRIOR, {"receivables": True, "rumour": True}, TESTS,
                  what="a result for an unknown test")
    tests = {**TESTS, "coin": (0.5, 0.5)}
    expect.close(s.call("posterior_after", 0.3, {"coin": True}, tests), 0.3, kind="closed_form", what="coin fired")
    expect.close(s.call("posterior_after", 0.3, {"coin": False}, tests), 0.3, kind="closed_form", what="coin did not fire")


@check("Hidden check", hidden=True, category="edge", concept="prob.base_rates",
       feedback="A hidden case asks for a target the prior already meets (no tests needed), a target that would need "
       "certainty, and tests whose likelihood ratio is not above 1, which can never raise the probability. The last "
       "two must raise ValueError.")
def reach_edges(s):
    expect.equal(s.call("tests_to_reach", 0.6, 0.60, 0.10, 0.5), 0, what="prior above the target")
    expect.raises(ValueError, s.fn("tests_to_reach"), PRIOR, 0.60, 0.10, 1.0, what="a target of certainty")
    expect.raises(ValueError, s.fn("tests_to_reach"), PRIOR, 0.30, 0.30, 0.5, what="a test with no information")
    expect.raises(ValueError, s.fn("tests_to_reach"), PRIOR, 0.20, 0.40, 0.5, what="a test that points the wrong way")


@check("Hidden check", hidden=True, category="numerical", concept="prob.odds_updating",
       feedback="A hidden case uses a different set of tests with rates far from Brightwater's, including several that "
       "did not fire and a weak prior. The same odds update must hold for any tests and any prior.")
def general(s):
    tests = {"a": (0.9, 0.3), "b": (0.2, 0.05), "c": (0.7, 0.4), "d": (0.05, 0.01)}
    results = {"a": False, "b": True, "c": False, "d": False}
    expect.close(s.call("posterior_after", 0.15, results, tests), reference(0.15, results, tests), kind="closed_form", what="other tests")
    expect.equal(s.call("tests_to_reach", 0.001, 0.8, 0.2, 0.75), reference_count(0.001, 0.8, 0.2, 0.75), what="weak prior")
