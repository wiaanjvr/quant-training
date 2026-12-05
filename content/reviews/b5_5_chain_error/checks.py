import math

import numpy as np

from qcheck import check, expect


def reference(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    d = x - x.mean()
    f = np.fft.rfft(d, 2 * n)
    acov = np.fft.irfft(f * np.conj(f))[:n]
    rho = acov[1:] / acov[0]
    stop = np.flatnonzero(rho <= 0)
    ess = n / (1 + 2 * (rho[: stop[0]] if len(stop) else rho).sum())
    return float(x.std(ddof=1) / math.sqrt(ess))


def ar(phi, n, seed):
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + rng.standard_normal()
    return x


@check("A sticky chain", concept="stat.mcmc_diagnostics",
       feedback="Use the effective sample size, not the raw count: n / (1 + 2 x the positive autocorrelations up to the "
       "first that is not positive).")
def sticky(s):
    x = ar(0.95, 20_000, 20261290)
    expect.close(s.call("mc_standard_error", x), reference(x), rel=1e-9, what="mc_standard_error(a sticky chain)")


@check("Independent draws", concept="stat.mcmc_diagnostics",
       feedback="With independent draws the autocorrelations hover around zero and the sum stops early, so the error is "
       "close to the usual sd / sqrt(n).")
def independent(s):
    x = np.random.default_rng(20261291).standard_normal(5000)
    expect.close(s.call("mc_standard_error", x), reference(x), rel=1e-9, what="mc_standard_error(independent draws)")


@check("A list, and a chain whose first autocorrelation is negative", category="edge", concept="stat.mcmc_diagnostics",
       feedback="Stop at the first lag that is not positive, even lag 1; accept a plain list.")
def edge(s):
    x = ar(-0.5, 3000, 20261292)
    expect.close(s.call("mc_standard_error", list(x)), reference(x), rel=1e-9, what="mc_standard_error(an alternating chain)")
