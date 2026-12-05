import math

import numpy as np

from qcheck import check, expect


def gamma_log(v):
    return 2 * math.log(v) - v / 0.1          # a Gamma(3, scale 0.1) posterior for a volatility, mean 0.3


@check("The Jacobian term", concept="stat.metropolis_hastings",
       feedback="The density of u = log(v) is the density of v at e^u times e^u, so the log target is "
       "log_density(exp(u)) + u.")
def jacobian(s):
    target = s.call("log_scale_target", gamma_log)
    for u in (math.log(0.1), math.log(0.3), math.log(0.8)):
        expect.close(target(u), gamma_log(math.exp(u)) + u, rel=1e-12, what=f"log_scale_target(gamma_log)({u:.4f})")


@check("A sampler with it finds the right mean", concept="stat.metropolis_hastings",
       feedback="With the right target, a random walk on u gives volatilities with mean 0.3 for this Gamma(3, scale 0.1) "
       "posterior; without the Jacobian the mean drops to 0.2.")
def sampler(s):
    target = s.call("log_scale_target", gamma_log)
    rng = np.random.default_rng(20261293)
    u, lp, draws = math.log(0.3), target(math.log(0.3)), []
    for _ in range(40_000):
        proposal = u + 0.8 * rng.standard_normal()
        lq = target(proposal)
        if math.log(rng.random()) < lq - lp:
            u, lp = proposal, lq
        draws.append(math.exp(u))
    x = np.array(draws)
    d = x - x.mean()
    f = np.fft.rfft(d, 2 * len(x))
    acov = np.fft.irfft(f * np.conj(f))[: len(x)]
    rho = acov[1:] / acov[0]
    stop = np.flatnonzero(rho <= 0)
    ess = len(x) / (1 + 2 * (rho[: stop[0]] if len(stop) else rho).sum())
    expect.estimate(float(x.mean()), 0.3, float(x.std(ddof=1) / math.sqrt(ess)), what="the sampler's mean volatility")


@check("Any log density", category="edge", concept="stat.metropolis_hastings",
       feedback="Return a function that works for whatever log density it is given.")
def any_density(s):
    target = s.call("log_scale_target", lambda v: -0.5 * (v - 1.0) ** 2)
    expect.close(target(0.0), 0.0, tol=1e-12, what="log_scale_target(normal around 1)(0.0)")
