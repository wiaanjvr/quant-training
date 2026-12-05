import math

from scipy import stats

from qcheck import check, expect


def ref(effect, sd, rules, alpha=0.05, power=0.8):
    return math.ceil(((stats.norm.ppf(1 - alpha / 2 / rules) + stats.norm.ppf(power)) * sd / effect) ** 2)


@check("Eight rules, ten basis points a month", concept="qr.preregistration",
       feedback="The hurdle is Bonferroni's for eight two-sided tests, not 1.96; add z for the power and solve for the months.")
def eight(s):
    expect.equal(int(s.call("months_to_decide", 0.001, 0.004, 8)), ref(0.001, 0.004, 8), what="months_to_decide(0.001, 0.004, 8)")


@check("One rule needs fewer months", concept="qr.preregistration",
       feedback="With one rule the hurdle is 1.96; the number of rules must enter the hurdle.")
def one(s):
    expect.equal(int(s.call("months_to_decide", 0.001, 0.004, 1)), ref(0.001, 0.004, 1), what="months_to_decide(0.001, 0.004, 1)")


@check("The level and the power are arguments", category="edge", concept="qr.preregistration",
       feedback="Use `alpha` and `power` as given, and round up: part of a month is still a month.")
def options(s):
    expect.equal(int(s.call("months_to_decide", 0.002, 0.005, 3, alpha=0.01, power=0.9)), ref(0.002, 0.005, 3, 0.01, 0.9),
                 what="months_to_decide(0.002, 0.005, 3, alpha=0.01, power=0.9)")
    expect.equal(int(s.call("months_to_decide", 0.0015, 0.003, 5)), ref(0.0015, 0.003, 5), what="months_to_decide(0.0015, 0.003, 5)")
