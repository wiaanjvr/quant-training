import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short

M1, S1, TE = 0.0142, 0.0192, 0.0665


def hits_distribution(post_mean, post_sd, monthly_sd, months):
    """Exact distribution of the replicated hit count: binomials mixed over the posterior of alpha, by quadrature."""
    nodes, weights = np.polynomial.hermite_e.hermegauss(120)
    alphas = post_mean + post_sd * nodes
    p = stats.norm.sf(0, alphas / 12, monthly_sd)
    k = np.arange(months + 1)
    pmf = stats.binom.pmf(k[None, :], months, p[:, None])
    return (weights / weights.sum()) @ pmf


def pair(s, name, args, label):
    got = s.call(name, *args)
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`{name}({label})` should return a pair of numbers, but it returned {short(got)}.")
    return float(got[0]), float(got[1])


@check("normal_predictive: parameter uncertainty plus noise", concept="stat.posterior_predictive",
       feedback="A new observation is the parameter plus independent noise, so the predictive mean is the posterior mean "
       "and the predictive variance is the posterior variance plus the noise variance.")
def predictive(s):
    mean, sd = pair(s, "normal_predictive", (M1, S1, TE), "0.0142, 0.0192, 0.0665")
    expect.close(mean, M1, kind="closed_form", what="normal_predictive(...)[0]")
    expect.close(sd, math.hypot(S1, TE), kind="closed_form", what="normal_predictive(...)[1]")
    mean, sd = pair(s, "normal_predictive", (0.01, 0.03, 0.04), "0.01, 0.03, 0.04")
    expect.close(sd, 0.05, kind="closed_form", what="normal_predictive(0.01, 0.03, 0.04)[1]")


@check("predictive_interval: equal tails", concept="stat.posterior_predictive",
       feedback="Take the (1 - level) / 2 and (1 + level) / 2 quantiles of the predictive normal distribution, whose "
       "standard deviation includes the noise.")
def interval(s):
    for level in (0.90, 0.5):
        low, high = pair(s, "predictive_interval", (M1, S1, TE, level), f"0.0142, 0.0192, 0.0665, {level}")
        sd = math.hypot(S1, TE)
        expect.close(low, stats.norm.ppf((1 - level) / 2, M1, sd), kind="closed_form", what=f"predictive_interval(..., {level})[0]")
        expect.close(high, stats.norm.ppf((1 + level) / 2, M1, sd), kind="closed_form", what=f"predictive_interval(..., {level})[1]")


@check("betabinom_pmf: hits in the next twelve months", concept="stat.posterior_predictive",
       feedback="Average the binomial over the beta posterior: P(k) = C(n, k) B(c + k, d + n - k) / B(c, d), for every k "
       "from 0 to n. The probabilities sum to one.")
def betabinom(s):
    got = np.asarray(s.call("betabinom_pmf", 21, 11, 12), dtype=float).ravel()
    want = stats.betabinom.pmf(np.arange(13), 12, 21, 11)
    expect.true(got.shape == (13,), f"`betabinom_pmf(21, 11, 12)` should hold 13 probabilities, for 0 to 12 hits, but holds {got.shape}.")
    for k in range(13):
        expect.close(got[k], want[k], kind="closed_form", what=f"betabinom_pmf(21, 11, 12)[{k}]")


@check("betabinom_pmf: no new trials, and a flat prior", category="edge", concept="stat.conjugate_updating",
       feedback="With n = 0 the only outcome is zero successes, probability one. With a Beta(1, 1) prior and nothing "
       "observed, every count from 0 to n is equally likely.")
def betabinom_edges(s):
    got = np.asarray(s.call("betabinom_pmf", 3, 2, 0), dtype=float).ravel()
    expect.true(got.shape == (1,) and abs(got[0] - 1) < 1e-12, f"`betabinom_pmf(3, 2, 0)` should be [1.0], but is {short(got)}.")
    got = np.asarray(s.call("betabinom_pmf", 1, 1, 5), dtype=float).ravel()
    expect.true(np.allclose(got, 1 / 6, atol=1e-12), f"`betabinom_pmf(1, 1, 5)` should be six equal probabilities of 1/6, but is {short(got)}.")


@check("ppc_pvalue: at least as large counts", category="edge", concept="stat.posterior_predictive",
       feedback="The upper-tail p-value counts replicated statistics greater than or equal to the observed one, so ties "
       "count. With whole-number statistics such as hit counts, ties are common.")
def pvalue(s):
    expect.close(s.call("ppc_pvalue", 11, [11, 12, 10, 3]), 0.5, kind="closed_form", what="ppc_pvalue(11, [11, 12, 10, 3])")
    expect.close(s.call("ppc_pvalue", 2.5, np.array([1.0, 2.0, 3.0, 4.0, 5.0])), 0.6, kind="closed_form",
                 what="ppc_pvalue(2.5, [1, 2, 3, 4, 5])")


@check("replicate_hits: the posterior predictive distribution of hit months", category="numerical",
       concept="stat.posterior_predictive",
       feedback="Each replicate needs its own alpha drawn from the posterior, then its own twelve months given that alpha. "
       "Drawing one alpha for all replicates, or using the posterior mean, gives a distribution that is too narrow.")
def replicated(s):
    n = 200_000
    got = np.asarray(s.call("replicate_hits", M1, S1, TE / math.sqrt(12), 12, n, np.random.default_rng(20261252)))
    expect.true(got.shape == (n,), f"`replicate_hits(..., 200_000, rng)` should give 200000 counts, but gave shape {got.shape}.")
    exact = hits_distribution(M1, S1, TE / math.sqrt(12), 12)
    p11 = exact[11:].sum()
    expect.estimate(float((got >= 11).mean()), p11, math.sqrt(p11 * (1 - p11) / n), what="the share of replicates with 11 or more hits")
    mean = exact @ np.arange(13)
    sd = math.sqrt(exact @ (np.arange(13) - mean) ** 2)
    expect.estimate(float(got.mean()), mean, sd / math.sqrt(n), what="the average replicated hit count")
    p3 = exact[:4].sum()
    expect.estimate(float((got <= 3).mean()), p3, math.sqrt(p3 * (1 - p3) / n), what="the share of replicates with 3 or fewer hits")


@check("replicate_hits with a confident posterior", category="edge", concept="stat.posterior_predictive",
       feedback="With a very precise posterior the replicates behave like a binomial at that alpha; with a wide one they "
       "spread further. Use the posterior and the monthly noise you are given.")
def precise(s):
    n = 100_000
    got = np.asarray(s.call("replicate_hits", 0.12, 0.001, 0.02, 24, n, np.random.default_rng(20261253)))
    exact = hits_distribution(0.12, 0.001, 0.02, 24)
    mean = exact @ np.arange(25)
    sd = math.sqrt(exact @ (np.arange(25) - mean) ** 2)
    expect.estimate(float(got.mean()), mean, sd / math.sqrt(n), what="the average hit count over 24 months")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw the alphas and the months from the `rng` you are given, so that a seed reproduces the replicates.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="replicate_hits"), "`replicate_hits` draws from global random state.")
    s.expect_reproducible("replicate_hits", M1, S1, TE / math.sqrt(12), 12, 200)
