from scipy import stats

from qcheck import check, expect, short

RELATIVES = [1.80, 0.95, 0.40]
PROBS = [0.30, 0.45, 0.25]


def mvsk(values, probs):
    return [float(x) for x in stats.rv_discrete(values=(values, probs)).stats(moments="mvsk")]


def profile(s, values, probs, what):
    got = s.call("scenario_profile", values, probs)
    keys = {"mean", "sd", "skewness", "excess_kurtosis"}
    expect.true(isinstance(got, dict) and set(got) == keys, f"`{what}` should be a dict with the keys {sorted(keys)}, but it is {short(got)}.")
    return got


@check("Mean and standard deviation of the three outcomes", concept="prob.variance",
       feedback="Weigh each outcome by its probability for the mean, and each squared deviation from that mean for the "
       "variance; the standard deviation is its square root.")
def spread(s):
    m, v, _, _ = mvsk(RELATIVES, PROBS)
    got = profile(s, RELATIVES, PROBS, "scenario_profile(RELATIVES, PROBS)")
    expect.close(got["mean"], m, kind="closed_form", what="scenario_profile(RELATIVES, PROBS)['mean']")
    expect.close(got["sd"], v**0.5, kind="closed_form", what="scenario_profile(RELATIVES, PROBS)['sd']")


@check("Skewness and excess kurtosis", concept="prob.moments",
       feedback="Divide the third central moment by sigma cubed and the fourth by sigma to the fourth, then subtract 3 "
       "from the second. A long right tail gives a positive skewness.")
def shape(s):
    for values, probs in ((RELATIVES, PROBS), ([-0.3, 0.05, 0.08], [0.1, 0.5, 0.4])):
        _, _, sk, ku = mvsk(values, probs)
        got = profile(s, values, probs, f"scenario_profile({values}, {probs})")
        expect.close(got["skewness"], sk, kind="closed_form", what=f"scenario_profile({values}, {probs})['skewness']")
        expect.close(got["excess_kurtosis"], ku, kind="closed_form", what=f"scenario_profile({values}, {probs})['excess_kurtosis']")


@check("The position's standard deviation in money", concept="prob.variance",
       feedback="The position is worth amount times the relative, and sd(aX) = |a| sd(X). Multiplying the variance by "
       "the amount, or the amount by the variance, gives a number in the wrong units.")
def money(s):
    _, v, _, _ = mvsk(RELATIVES, PROBS)
    for amount in (2_000_000, 350_000):
        expect.close(s.call("position_sd", amount, RELATIVES, PROBS), amount * v**0.5, kind="closed_form",
                     what=f"position_sd({amount}, RELATIVES, PROBS)")
