import math

import numpy as np
from scipy import integrate, stats

from qcheck import check, expect, short

M, S = 0.05, 0.18
MEAN_G = math.exp(M + S**2 / 2)


def note(z):
    return np.maximum(np.exp(M + S * z) - 1, 0.0)


def protection(z):
    return np.maximum(1 - np.exp(M + S * z), 0.0)


def growth(z):
    return np.exp(M + S * z)


def E(f):
    """Expectation over a standard normal by quadrature, split at the payoff's kink."""
    return integrate.quad(lambda z: float(f(np.array(z))) * stats.norm.pdf(z), -12, 12, limit=400, points=[-M / S])[0]


def truth(payoff):
    """Exact mean, and the variance per draw of the plain, antithetic-pair and control-variate estimators, with the
    optimal coefficient and the large-sample standard deviation of its estimate (times sqrt(n))."""
    mean = E(payoff)
    var = E(lambda z: payoff(z) ** 2) - mean**2
    var_pair = E(lambda z: ((payoff(z) + payoff(-z)) / 2) ** 2) - mean**2
    var_g = math.exp(2 * M + S**2) * (math.exp(S**2) - 1)
    cov = E(lambda z: payoff(z) * growth(z)) - mean * MEAN_G
    gamma = cov / var_g
    var_cv = var - cov**2 / var_g
    sandwich = E(lambda z: (growth(z) - MEAN_G) ** 2 * (payoff(z) - mean - gamma * (growth(z) - MEAN_G)) ** 2) / var_g**2
    return {"mean": mean, "var": var, "var_pair": var_pair, "gamma": gamma, "var_cv": var_cv, "gamma_sd": math.sqrt(sandwich)}


NOTE, PROTECTION = truth(note), truth(protection)


def pair(s, name, args, label, size=2):
    got = s.call(name, *args)
    expect.true(isinstance(got, (tuple, list)) and len(got) == size,
                f"`{label}` should return a tuple of {size} numbers, but it returned {short(got)}.")
    return [float(v) for v in got]


@check("plain_estimate: the note's value and its standard error", concept="stat.monte_carlo_design",
       feedback="Average the payoffs of n standard normals drawn from `rng`, and divide their sample standard deviation "
       "(ddof=1) by sqrt(n).")
def plain(s):
    n = 200_000
    est, se = pair(s, "plain_estimate", (note, n, np.random.default_rng(20261218)), "plain_estimate(note, 200_000, rng)")
    want = math.sqrt(NOTE["var"] / n)
    expect.estimate(est, NOTE["mean"], want, what="plain_estimate(note, 200_000, rng)[0]")
    expect.close(se, want, rel=0.03, what="plain_estimate(note, 200_000, rng)[1]")


@check("antithetic_estimate: pairs of z and -z", concept="stat.variance_reduction",
       feedback="Draw n_pairs standard normals, average payoff(z) and payoff(-z) for each, and report the mean of those "
       "averages with their sample standard deviation over sqrt(n_pairs).")
def antithetic(s):
    n = 100_000
    est, se = pair(s, "antithetic_estimate", (note, n, np.random.default_rng(20261219)), "antithetic_estimate(note, 100_000, rng)")
    want = math.sqrt(NOTE["var_pair"] / n)
    expect.estimate(est, NOTE["mean"], want, what="antithetic_estimate(note, 100_000, rng)[0]")
    expect.close(se, want, rel=0.03, what="antithetic_estimate(note, 100_000, rng)[1]")


@check("antithetic_estimate: the error comes from the pairs", category="edge", concept="stat.variance_reduction",
       feedback="A payoff linear in z averages exactly its intercept over every pair, so its antithetic standard error is "
       "zero; and z^2 is the same for z and -z, so each pair average is z^2 with standard deviation sqrt(2). Both "
       "follow only if the standard error is taken over the pair averages, not over all 2n payoffs.")
def antithetic_pairs(s):
    est, se = pair(s, "antithetic_estimate", (lambda z: 2.0 + 3.0 * z, 1000, np.random.default_rng(20261220)),
                   "antithetic_estimate(lambda z: 2 + 3 z, 1000, rng)")
    expect.close(est, 2.0, tol=1e-9, what="antithetic_estimate(lambda z: 2 + 3 z, 1000, rng)[0]")
    expect.close(se, 0.0, tol=1e-9, what="antithetic_estimate(lambda z: 2 + 3 z, 1000, rng)[1]")
    n = 200_000
    est, se = pair(s, "antithetic_estimate", (lambda z: z**2, n, np.random.default_rng(20261221)),
                   "antithetic_estimate(lambda z: z ** 2, 200_000, rng)")
    expect.estimate(est, 1.0, math.sqrt(2 / n), what="antithetic_estimate(lambda z: z ** 2, 200_000, rng)[0]")
    expect.close(se, math.sqrt(2 / n), rel=0.03, what="antithetic_estimate(lambda z: z ** 2, 200_000, rng)[1]")


@check("control_variate_estimate: the note, with the growth factor as control", concept="stat.variance_reduction",
       feedback="Estimate gamma as the sample covariance of payoff and control over the control's sample variance, "
       "subtract gamma (control - control_mean) from each payoff, and report the mean and standard error of the "
       "adjusted values with gamma.")
def control(s):
    n = 200_000
    est, se, gamma = pair(s, "control_variate_estimate", (note, growth, MEAN_G, n, np.random.default_rng(20261222)),
                          "control_variate_estimate(note, growth, mean_g, 200_000, rng)", size=3)
    want = math.sqrt(NOTE["var_cv"] / n)
    expect.estimate(est, NOTE["mean"], want, what="control_variate_estimate(...)[0]")
    expect.close(se, want, rel=0.03, what="control_variate_estimate(...)[1]")
    expect.estimate(gamma, NOTE["gamma"], NOTE["gamma_sd"] / math.sqrt(n), what="control_variate_estimate(...)[2]")


@check("control_variate_estimate: a negative coefficient, and an exact relationship", category="edge",
       concept="stat.variance_reduction",
       feedback="Downside protection falls as the growth factor rises, so its optimal gamma is negative: estimate it, "
       "never assume its sign. And a payoff that is exactly 3 + 2 G is known exactly once E[G] is known: gamma 2, no error.")
def control_edges(s):
    n = 200_000
    est, se, gamma = pair(s, "control_variate_estimate", (protection, growth, MEAN_G, n, np.random.default_rng(20261223)),
                          "control_variate_estimate(protection, growth, mean_g, 200_000, rng)", size=3)
    want = math.sqrt(PROTECTION["var_cv"] / n)
    expect.estimate(est, PROTECTION["mean"], want, what="control_variate_estimate(protection, ...)[0]")
    expect.close(se, want, rel=0.03, what="control_variate_estimate(protection, ...)[1]")
    expect.estimate(gamma, PROTECTION["gamma"], PROTECTION["gamma_sd"] / math.sqrt(n), what="control_variate_estimate(protection, ...)[2]")
    est, se, gamma = pair(s, "control_variate_estimate", (lambda z: 3 + 2 * growth(z), growth, MEAN_G, 500,
                                                          np.random.default_rng(20261224)),
                          "control_variate_estimate(lambda z: 3 + 2 G, growth, mean_g, 500, rng)", size=3)
    expect.close(est, 3 + 2 * MEAN_G, tol=1e-9, what="control_variate_estimate(lambda z: 3 + 2 G, ...)[0]")
    expect.close(gamma, 2.0, tol=1e-9, what="control_variate_estimate(lambda z: 3 + 2 G, ...)[2]")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw every standard normal from the `rng` you are given, never from `np.random` directly: then one seed "
       "reproduces a result exactly and another seed changes it.")
def reproducible(s):
    for name in ("plain_estimate", "antithetic_estimate", "control_variate_estimate"):
        expect.true(not s.uses_global_random(within=name), f"`{name}` draws from global random state instead of `rng`.")
    s.expect_reproducible("plain_estimate", note, 1000)
    s.expect_reproducible("antithetic_estimate", note, 1000)
    s.expect_reproducible("control_variate_estimate", note, growth, MEAN_G, 1000)


def ref_plain(payoff, n, rng):
    v = payoff(rng.standard_normal(n))
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(n))


def ref_anti(payoff, n_pairs, rng):
    z = rng.standard_normal(n_pairs)
    v = 0.5 * payoff(z) + 0.5 * payoff(-z)
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(n_pairs))


def ref_cv(payoff, control, control_mean, n, rng):
    z = rng.standard_normal(n)
    y, g = payoff(z), control(z)
    gc = g - g.mean()
    gamma = float((gc @ (y - y.mean())) / (gc @ gc))
    v = y - gamma * (g - control_mean)
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(n)), gamma


def anti_all_values(payoff, n_pairs, rng):
    """Faulty: treats the 2n payoffs as independent draws."""
    z = rng.standard_normal(n_pairs)
    v = np.concatenate([payoff(z), payoff(-z)])
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(2 * n_pairs))


def cv_wrong_sign(payoff, control, control_mean, n, rng):
    """Faulty: adds the adjustment instead of subtracting it."""
    est, se, gamma = ref_cv(payoff, control, control_mean, n, rng)
    z = rng.standard_normal(n)
    y, g = payoff(z), control(z)
    v = y + gamma * (g - control_mean)
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(n)), gamma


REFERENCE = {"plain_estimate": ref_plain, "antithetic_estimate": ref_anti, "control_variate_estimate": ref_cv}


@check("Your tests pass on correct estimators", concept="se.unit_tests",
       feedback="Each test must hold for a correct implementation whatever the seed: assert exact values only where the "
       "mathematics makes them exact (a linear payoff, an exact relationship), and compare sampled values with a "
       "tolerance of several standard errors.")
def tests_sound(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Write at least two `test_` functions; I found {len(tests)}.")
    failed = [(name, message) for name, ok, message in s.run_tests(REFERENCE) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails against correct estimators ({failed[0][1]})." if failed else "")


@check("Your tests catch an antithetic error taken over all 2n payoffs", concept="se.unit_tests",
       feedback="Assert on the antithetic standard error in a case where you know it exactly: a payoff linear in z has "
       "an antithetic error of zero, and z^2 has sqrt(2 / n_pairs). Treating the 2n payoffs as independent gets both wrong.")
def catches_anti(s):
    s.expect_tests_catch("antithetic_estimate", anti_all_values, "takes the standard error over all 2n payoffs")


@check("Your tests catch a control variate with the wrong sign", concept="se.unit_tests",
       feedback="Assert on the estimate in a case where the answer is exact: a payoff that is exactly a + b G, with E[G] "
       "known, must come back as a + b E[G] to rounding error. Adding the adjustment instead of subtracting it does not.")
def catches_sign(s):
    s.expect_tests_catch("control_variate_estimate", cv_wrong_sign, "adds gamma (G - E[G]) instead of subtracting it")
