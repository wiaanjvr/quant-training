import math

from qcheck import check, expect, short


def scored(s, args, label):
    got = s.call("information_criteria", *args)
    expect.true(isinstance(got, dict) and {"aic", "bic", "best_aic", "best_bic"} <= set(got),
                f"`information_criteria({label})` should return a dict with \"aic\", \"bic\", \"best_aic\" and \"best_bic\", but it returned {short(got)}.")
    return got


@check("Tobias's three models", concept="stat.model_comparison",
       feedback="AIC = 2k - 2 log L and BIC = k ln(n) - 2 log L, one per model in the order given.")
def three(s):
    got = scored(s, ([210.0, 212.5, 214.0], [2, 2, 3], 120), "Tobias's three models")
    expect.seq_close(list(got["aic"]), [-416.0, -421.0, -422.0], tol=1e-9, what='information_criteria(...)["aic"]')
    ln = math.log(120)
    expect.seq_close(list(got["bic"]), [2 * ln - 420.0, 2 * ln - 425.0, 3 * ln - 428.0], tol=1e-9, what='information_criteria(...)["bic"]')


@check("The two criteria can disagree", concept="stat.model_comparison",
       feedback="Lower is better for both. AIC charges 2 per parameter and prefers the t; BIC charges ln(120) = 4.79 and "
       "prefers the Laplace. Report the position in the list, starting from 0.")
def disagree(s):
    got = scored(s, ([210.0, 212.5, 214.0], [2, 2, 3], 120), "Tobias's three models")
    expect.equal(int(got["best_aic"]), 2, what='information_criteria(...)["best_aic"]')
    expect.equal(int(got["best_bic"]), 1, what='information_criteria(...)["best_bic"]')


@check("More data makes BIC stricter", category="edge", concept="stat.model_comparison",
       feedback="Use the n you are given: BIC's charge per parameter is ln(n), so with 10 observations it is 2.30, close to "
       "AIC's 2, and both criteria then pick the same model.")
def small(s):
    got = scored(s, ([10.0, 12.0], [1, 2], 10), "two models on 10 observations")
    expect.seq_close(list(got["bic"]), [math.log(10) - 20.0, 2 * math.log(10) - 24.0], tol=1e-9, what='information_criteria(...)["bic"]')
    expect.equal(int(got["best_bic"]), 1, what='information_criteria(...)["best_bic"]')
    expect.equal(int(got["best_aic"]), 1, what='information_criteria(...)["best_aic"]')
