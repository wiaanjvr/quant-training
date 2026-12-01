import math

from qcheck import check, expect


def cdf(k, rate):
    return sum(math.exp(-rate) * rate**j / math.factorial(j) for j in range(k + 1))


def smallest(rate, risk):
    k = 0
    while 1 - cdf(k, rate) > risk:
        k += 1
    return k


@check("Four or more failures in a week: about 0.109", concept="prob.common_distributions",
       feedback="P(N >= 4) is one minus P(N <= 3). With scipy, `sf(3)`: `sf(x)` is P(N > x), so 'four or more' is "
       "`sf(k - 1)`.")
def four(s):
    expect.close(s.call("p_at_least", 4, 1.8), 1 - cdf(3, 1.8), kind="closed_form", what="p_at_least(4, 1.8)")
    expect.close(s.call("p_at_least", 1, 0.5), 1 - math.exp(-0.5), kind="closed_form", what="p_at_least(1, 0.5)")


@check("Plan for 4 failures to be overrun in at most one week in twenty", concept="prob.pmf_pdf_cdf",
       feedback="You want the smallest k whose cdf reaches 1 - risk: the (1 - risk) quantile of the Poisson. Check "
       "that P(more than k) is at most the risk and P(more than k - 1) is not.")
def plan(s):
    for rate, risk in [(1.8, 0.05), (1.8, 0.01), (6.0, 0.05)]:
        expect.equal(s.call("plan_for", rate, risk), smallest(rate, risk), what=f"plan_for({rate}, {risk})")


@check("Zero or more failures is certain", category="edge", concept="prob.pmf_pdf_cdf",
       feedback="Every week has zero or more failures, so P(N >= 0) = 1.")
def zero(s):
    expect.close(s.call("p_at_least", 0, 1.8), 1.0, kind="closed_form", what="p_at_least(0, 1.8)")
