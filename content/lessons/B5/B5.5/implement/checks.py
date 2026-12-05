import math

import numpy as np

from qcheck import check, expect, short

M1, S1 = 0.0142, 0.0192


def ess_ref(x):
    """The brief's definition, with the autocovariances from one FFT rather than a loop."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    d = x - x.mean()
    f = np.fft.rfft(d, 2 * n)
    acov = np.fft.irfft(f * np.conj(f))[:n] / n
    rho = acov[1:] / acov[0]
    stop = np.flatnonzero(rho <= 0)
    keep = rho[: stop[0]] if len(stop) else rho
    return n / (1 + 2 * keep.sum())


def rhat_ref(chains):
    chains = np.asarray(chains, dtype=float)
    m, n = chains.shape
    means = chains.mean(axis=1)
    W = np.mean([np.sum((c - c.mean()) ** 2) / (n - 1) for c in chains])
    B = n * np.sum((means - means.mean()) ** 2) / (m - 1)
    return math.sqrt(((n - 1) / n * W + B / n) / W)


def log_normal(theta):
    return -0.5 * ((theta[0] - M1) / S1) ** 2


def log_gamma3(theta):
    return 2 * math.log(theta[0]) - theta[0] if theta[0] > 0 else -math.inf


COV = np.array([[1.0, 0.6], [0.6, 2.0]])
PREC = np.linalg.inv(COV)


def log_two(theta):
    return -0.5 * theta @ PREC @ theta


def run(s, target, start, step, n, seed, label):
    got = s.call("metropolis", target, start, step, n, np.random.default_rng(seed))
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`metropolis({label})` should return (chain, acceptance_rate), but returned {short(got)}.")
    chain = np.asarray(got[0], dtype=float)
    expect.true(chain.shape == (n, len(start)), f"`metropolis({label})` should return a chain of shape ({n}, {len(start)}), but its shape is {chain.shape}.")
    return chain, float(got[1])


# The brief fixes the sampler (random-walk Metropolis, normal steps), so each check's chain has the same sampling
# distribution in every correct implementation. These standard errors are the spread of each moment over 40,000
# independent chains with exactly the check's target, step, start and length
# (content/datasets/generators/lesson_files/b5a/b5_5_check_constants.py). A chain's own ESS understates them, and
# correct samplers judged by it failed about one run in 800 on the Gamma target and one in 1,300 on the other two. The
# tails are a little heavier than normal, hence z = 4.5, and 5 for the right-skewed Gamma variance.
SE = {"kittiwake": (0.000181, 5.06e-6), "gamma": (0.0219, 0.0854), "two_d": ((0.0124, 0.0164), (0.0175, 0.0329))}


def moment(values, truth, se, label, z=4.5):
    """A posterior moment from the chain, judged by the sampler's known standard error at this chain length."""
    expect.estimate(float(np.mean(values)), truth, se, z=z, what=label)


@check("metropolis: Kittiwake's posterior, by simulation", concept="stat.metropolis_hastings",
       feedback="Propose the current state plus step times standard normals from `rng`; accept when log(U) is below the "
       "difference of the log targets; otherwise keep the current state, and record the state after every step. The "
       "chain's mean and variance must match N(0.0142, 0.0192^2) to within their Monte Carlo error.")
def kittiwake(s):
    chain, rate = run(s, log_normal, [M1], 2.4 * S1, 50_000, 20261268, "log_kittiwake, [0.0142], 0.046, 50_000, rng")
    x = chain[:, 0]
    moment(x, M1, SE["kittiwake"][0], "the chain's mean")
    moment((x - M1) ** 2, S1**2, SE["kittiwake"][1], "the chain's variance about the posterior mean")


@check("The acceptance rate matches the theory, and every rejection is recorded", concept="stat.metropolis_hastings",
       feedback="For a normal target and normal steps the acceptance rate is (2 / pi) arctan(2 sigma / step): about 0.44 "
       "at a step of 2.4 sigma. A rejected proposal must leave the chain where it was for that step, so the number of "
       "repeated states equals the number of rejections.")
def acceptance(s):
    for k in (0.5, 2.4, 10.0):
        chain, rate = run(s, log_normal, [M1], k * S1, 20_000, 20261269, f"log_kittiwake, ..., step {k} sd")
        expect.close(rate, 2 / math.pi * math.atan(2 / k), tol=0.02, what=f"the acceptance rate with a step of {k} posterior sds")
        repeats = int(np.sum(np.all(chain[1:] == chain[:-1], axis=1)))
        expect.true(abs(repeats - (1 - rate) * 20_000) <= 1.5,
                    f"With an acceptance rate of {rate:.3f} the chain should repeat its state about {(1 - rate) * 20_000:.0f} "
                    f"times, but it repeats {repeats} times: every step, accepted or not, belongs in the chain.")


@check("A skewed target that is zero below zero", category="edge", concept="stat.metropolis_hastings",
       feedback="A Gamma(3, 1) target has mean 3 and variance 3, and its log density is minus infinity below zero, so "
       "those proposals are always rejected. A sampler that drops rejections, or accepts by comparing U with the log "
       "ratio, lands on the wrong moments.")
def skewed(s):
    chain, rate = run(s, log_gamma3, [3.0], 2.0, 60_000, 20261270, "log_gamma3, [3.0], 2.0, 60_000, rng")
    x = chain[:, 0]
    expect.true(x.min() > 0, "The chain entered the region where the target is zero.")
    moment(x, 3.0, SE["gamma"][0], "the Gamma(3, 1) chain's mean")
    moment((x - 3.0) ** 2, 3.0, SE["gamma"][1], "the Gamma(3, 1) chain's variance", z=5.0)


@check("Two dimensions, with a step for each", concept="stat.metropolis_hastings",
       feedback="With a d-dimensional start, draw d standard normals per proposal and multiply by `step`, a number or an "
       "array of d step sizes. Each coordinate's marginal must come out right.")
def two_d(s):
    chain, rate = run(s, log_two, [0.0, 0.0], np.array([2.0, 2.8]), 60_000, 20261271, "a correlated 2-d normal")
    for i in range(2):
        moment(chain[:, i], 0.0, SE["two_d"][i][0], f"the mean of coordinate {i}")
        moment(chain[:, i] ** 2, COV[i, i], SE["two_d"][i][1], f"the variance of coordinate {i}")


@check("Every draw comes from rng", category="quality", concept="se.reproducibility",
       feedback="Draw the proposals and the uniforms from the `rng` you are given, so that one seed reproduces a chain.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="metropolis"), "`metropolis` draws from global random state instead of `rng`.")
    s.expect_reproducible("metropolis", log_normal, [M1], 0.046, 200)


@check("effective_sample_size: the brief's definition", concept="stat.mcmc_diagnostics",
       feedback="Autocorrelation at lag l: the sum of products of deviations from the mean l apart, divided by n, over the "
       "sum of squared deviations divided by n. Add them up from lag 1 while they stay positive, stopping at the first "
       "that is zero or negative, and return n / (1 + 2 x that sum).")
def ess(s):
    rng = np.random.default_rng(20261272)
    ar = np.zeros(5000)
    for t in range(1, 5000):
        ar[t] = 0.9 * ar[t - 1] + rng.standard_normal()
    expect.close(s.call("effective_sample_size", ar), ess_ref(ar), rel=1e-9, what="effective_sample_size(an AR(1) series with coefficient 0.9)")
    iid = np.random.default_rng(20261273).standard_normal(3000)
    expect.close(s.call("effective_sample_size", iid), ess_ref(iid), rel=1e-9, what="effective_sample_size(3000 independent draws)")


@check("effective_sample_size: a series that alternates", category="edge", concept="stat.mcmc_diagnostics",
       feedback="When the lag-1 autocorrelation is already negative the sum is empty and the effective sample size is n "
       "itself. Stop at the first lag that is not positive; do not skip over it.")
def alternating(s):
    x = np.tile([1.0, -1.0], 500) + 0.01 * np.random.default_rng(20261274).standard_normal(1000)
    expect.close(s.call("effective_sample_size", x), ess_ref(x), rel=1e-9, what="effective_sample_size(an alternating series)")
    expect.close(s.call("effective_sample_size", list(x)), 1000.0, rel=1e-9, what="effective_sample_size(a list)")


@check("r_hat: chains that agree and chains that do not", concept="stat.mcmc_diagnostics",
       feedback="W is the mean of the chains' variances (ddof=1); B is n times the variance (ddof=1) of the chain means; "
       "R-hat is the square root of ((n - 1) / n W + B / n) over W.")
def rhat(s):
    rng = np.random.default_rng(20261275)
    agree = rng.standard_normal((4, 1000))
    apart = agree + np.array([[0.0], [0.5], [-0.5], [1.0]])
    for chains, label in ((agree, "four chains that agree"), (apart, "four chains with different centres")):
        expect.close(s.call("r_hat", chains), rhat_ref(chains), rel=1e-9, what=f"r_hat({label})")
    expect.close(s.call("r_hat", [list(c) for c in agree[:2, :50]]), rhat_ref(agree[:2, :50]), rel=1e-9, what="r_hat(two short chains as lists)")
