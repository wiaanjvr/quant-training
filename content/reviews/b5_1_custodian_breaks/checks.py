import math

import numpy as np
from scipy import optimize, stats

from qcheck import check, expect, short

MONTH = [2, 0, 1, 3, 1, 4, 2, 0, 2, 1, 5, 2, 1, 0, 3, 2, 1, 2, 3, 2]


def reference(counts):
    """The maximum by a bounded one-dimensional search, and the curvature by a second difference."""
    counts = np.asarray(counts, dtype=float)
    nll = lambda lam: -stats.poisson.logpmf(counts, lam).sum()
    best = optimize.minimize_scalar(nll, bounds=(1e-6, 50), method="bounded", options={"xatol": 1e-12}).x
    h = 1e-4 * best
    curvature = (nll(best + h) - 2 * nll(best) + nll(best - h)) / h**2
    return best, 1 / math.sqrt(curvature), -nll(best)


def fitted(s, counts, label):
    got = s.call("poisson_fit", counts)
    expect.true(isinstance(got, dict) and {"rate", "rate_se", "loglik"} <= set(got),
                f"`poisson_fit({label})` should return a dict with \"rate\", \"rate_se\" and \"loglik\", but it returned {short(got)}.")
    return got


@check("This month's breaks", concept="stat.mle",
       feedback="The Poisson log-likelihood peaks at the mean count; the log-likelihood there is the sum of "
       "`stats.poisson.logpmf(counts, rate)`.")
def month(s):
    got = fitted(s, MONTH, "this month's counts")
    rate, se, ll = reference(MONTH)
    expect.close(got["rate"], rate, kind="numerical", what='poisson_fit(counts)["rate"]')
    expect.close(got["loglik"], ll, kind="numerical", what='poisson_fit(counts)["loglik"]')


@check("The standard error comes from the curvature", concept="stat.fisher_information",
       feedback="The observed information is (total count) / rate^2, which is n / rate at the estimate: the standard "
       "error is sqrt(rate / n), not sqrt(rate) and not rate / sqrt(n).")
def standard_error(s):
    got = fitted(s, MONTH, "this month's counts")
    expect.close(got["rate_se"], reference(MONTH)[1], rel=1e-4, what='poisson_fit(counts)["rate_se"]')


@check("A quieter quarter", category="edge", concept="stat.fisher_information",
       feedback="The same formulas for any record: a long run of mostly zero days has a small rate and a small standard "
       "error.")
def quarter(s):
    counts = [0] * 40 + [1] * 15 + [2] * 4 + [3]
    got = fitted(s, counts, "a quieter quarter")
    rate, se, ll = reference(counts)
    expect.close(got["rate"], rate, kind="numerical", what='poisson_fit(quarter)["rate"]')
    expect.close(got["rate_se"], se, rel=1e-4, what='poisson_fit(quarter)["rate_se"]')
    expect.close(got["loglik"], ll, kind="numerical", what='poisson_fit(quarter)["loglik"]')
