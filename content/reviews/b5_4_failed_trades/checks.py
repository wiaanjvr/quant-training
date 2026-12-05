import math

from scipy import special

from qcheck import check, expect, short


def pmf(k, n, c, d):
    return math.exp(math.log(special.comb(n, k)) + special.betaln(c + k, d + n - k) - special.betaln(c, d))


def outlook(s, args, label):
    got = s.call("failures_outlook", *args)
    expect.true(isinstance(got, dict) and {"expected", "prob_three_or_more"} <= set(got),
                f"`failures_outlook({label})` should return a dict with \"expected\" and \"prob_three_or_more\", but it returned {short(got)}.")
    return got


@check("The new broker", concept="stat.posterior_predictive",
       feedback="Update the prior to Beta(1 + 3, 49 + 117), then average the binomial for 60 trades over it: the "
       "beta-binomial. Its mean is 60 x 4 / 170.")
def broker(s):
    got = outlook(s, (1, 49, 3, 120, 60), "1, 49, 3, 120, 60")
    expect.close(got["expected"], 60 * 4 / 170, kind="closed_form", what='failures_outlook(...)["expected"]')
    expect.close(got["prob_three_or_more"], 1 - sum(pmf(k, 60, 4, 166) for k in range(3)), kind="closed_form",
                 what='failures_outlook(...)["prob_three_or_more"]')


@check("Not a binomial at the posterior mean", concept="stat.posterior_predictive",
       feedback="Plugging the posterior mean rate into a binomial ignores the uncertainty in the rate and makes three or "
       "more failures look less likely than it is.")
def not_plugin(s):
    got = outlook(s, (1, 49, 3, 120, 60), "1, 49, 3, 120, 60")
    p = 4 / 170
    plugin = 1 - sum(math.comb(60, k) * p**k * (1 - p) ** (60 - k) for k in range(3))
    expect.true(abs(float(got["prob_three_or_more"]) - plugin) > 1e-3, "This is the plug-in binomial's answer, not the predictive one.")


@check("Another broker", category="edge", concept="stat.conjugate_updating",
       feedback="Use the prior and the record you are given, including a record with no failures at all.")
def another(s):
    got = outlook(s, (2, 98, 0, 40, 25), "2, 98, 0, 40, 25")
    expect.close(got["expected"], 25 * 2 / 140, kind="closed_form", what='failures_outlook(2, 98, 0, 40, 25)["expected"]')
    expect.close(got["prob_three_or_more"], 1 - sum(pmf(k, 25, 2, 138) for k in range(3)), kind="closed_form",
                 what='failures_outlook(2, 98, 0, 40, 25)["prob_three_or_more"]')
