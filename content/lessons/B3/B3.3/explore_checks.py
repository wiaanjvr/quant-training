import numpy as np

from qcheck import check, expect


def own_posterior(s):
    p, sens, fpr = s.var("base_rate"), s.var("sensitivity"), s.var("false_positive_rate")
    return sens * p / (sens * p + fpr * (1 - p))


@check("base_rate raised to 0.20")
def e1(s):
    expect.close(s.var("base_rate"), 0.20, tol=1e-9, what="base_rate")


@check("false alarms cut to 1% at a 2% base rate")
def e2(s):
    expect.close(s.var("base_rate"), 0.02, tol=1e-9, what="base_rate")
    expect.close(s.var("false_positive_rate"), 0.01, tol=1e-9, what="false_positive_rate")


@check("posterior_two after a second test with a likelihood ratio of 10")
def e3(s):
    odds = own_posterior(s) / (1 - own_posterior(s))
    expect.close(s.var("posterior_odds"), odds, rel=1e-9, what="posterior_odds")
    expect.close(s.var("posterior_two"), odds * 10 / (1 + odds * 10), rel=1e-9, what="posterior_two")


@check("simulated: the share of flagged companies that are misstated")
def e4(s):
    truth = own_posterior(s)
    p, sens, fpr = s.var("base_rate"), s.var("sensitivity"), s.var("false_positive_rate")
    flagged = 200_000 * (sens * p + fpr * (1 - p))
    expect.estimate(s.var("simulated"), truth, np.sqrt(truth * (1 - truth) / flagged), z=5, what="simulated")
