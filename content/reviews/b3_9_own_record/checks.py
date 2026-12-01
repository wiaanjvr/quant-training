import math

from qcheck import check, expect


def upper(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


@check("The standard error of 60 months", concept="prob.standard_error",
       feedback="An average of n independent months has standard deviation sd / sqrt(n): divide by the square root of "
       "the number of months, not by the number itself.")
def error(s):
    expect.close(s.call("standard_error", 0.012, 60), 0.012 / math.sqrt(60), kind="closed_form", what="standard_error(0.012, 60)")


@check("The chance that luck alone matches the record", concept="prob.clt",
       feedback="With no edge, the average is approximately normal with mean 0 and standard deviation sd / sqrt(n). The "
       "probability of the record or better is the upper tail beyond mean / (sd / sqrt(n)).")
def luck(s):
    z = 0.0015 / (0.012 / math.sqrt(60))
    expect.close(s.call("luck_probability", 0.0015, 0.012, 60), upper(z), kind="closed_form", what="luck_probability(0.0015, 0.012, 60)")
    expect.close(s.call("luck_probability", 0.0, 0.012, 60), 0.5, kind="closed_form", what="luck_probability(0.0, 0.012, 60)")


@check("A longer record of the same average is harder to explain by luck", category="edge", concept="prob.standard_error",
       feedback="The standard error shrinks like 1 / sqrt(n), so the same average sits more standard errors from zero in a "
       "longer record, and its upper-tail probability falls.")
def longer(s):
    short = s.call("luck_probability", 0.0015, 0.012, 60)
    long = s.call("luck_probability", 0.0015, 0.012, 240)
    expect.close(long, upper(0.0015 / (0.012 / math.sqrt(240))), kind="closed_form", what="luck_probability(0.0015, 0.012, 240)")
    expect.true(long < short, "Four times the months should make luck a less likely explanation for the same average.")
