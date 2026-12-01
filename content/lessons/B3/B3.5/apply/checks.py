import math

import numpy as np
from scipy import integrate, stats

from qcheck import check, expect, short

M, S = 0.06, 0.30
N = 200_000


def payoff(r, coupon=11.0, barrier=0.70):
    return coupon + (100.0 if r >= barrier else 100.0 * r)


def exact_moments(m=M, s=S, coupon=11.0, barrier=0.70):
    """Mean and standard deviation of the payoff by numerical integration against the lognormal density."""
    density = stats.lognorm(s, scale=math.exp(m))
    above = density.sf(barrier)
    below1 = integrate.quad(lambda r: (coupon + 100 * r) * density.pdf(r), 0, barrier)[0]
    below2 = integrate.quad(lambda r: (coupon + 100 * r) ** 2 * density.pdf(r), 0, barrier)[0]
    mean = below1 + (coupon + 100) * above
    return mean, math.sqrt(below2 + (coupon + 100) ** 2 * above - mean**2)


MEAN, SD = exact_moments()


def drawn(s, n, seed):
    what = f"simulate_relatives(0.06, 0.30, {n}, rng)"
    r = s.call("simulate_relatives", M, S, n, rng=np.random.default_rng(seed))
    expect.true(isinstance(r, np.ndarray) and r.shape == (n,), f"`{what}` should be an array of {n} relatives, but it is {short(r)}.")
    expect.true(bool((r > 0).all()), f"`{what}` contains relatives at or below zero; a lognormal R is always positive.")
    return r, what


@check("simulate_relatives: positive, reproducible, drawn from rng", concept="prob.lotus",
       feedback="Exponentiate normal draws from the `rng` you are given: `np.exp(rng.normal(m, s, n))`. Global "
       "`np.random` functions ignore the seed you were passed.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_relatives"),
                "`simulate_relatives` draws from global random state instead of `rng`.")
    drawn(s, 1000, 20261202)
    s.expect_reproducible("simulate_relatives", M, S, 500)


@check("ln R has mean m and standard deviation s", category="numerical", concept="prob.pmf_pdf_cdf",
       feedback="m and s are the mean and standard deviation of ln R, not of R. `rng.normal(m, s, n)` takes the "
       "standard deviation, and the relatives are its exponential.")
def log_moments(s):
    r, what = drawn(s, N, 20261203)
    logs = np.log(r)
    expect.estimate(logs.mean(), M, S / math.sqrt(N), what=f"np.log({what}).mean()")
    expect.estimate(logs.std(ddof=1), S, S / math.sqrt(2 * N), what=f"np.log({what}).std(ddof=1)")
    mean_r = math.exp(M + S**2 / 2)
    sd_r = math.sqrt((math.exp(S**2) - 1) * math.exp(2 * M + S**2))
    expect.estimate(r.mean(), mean_r, sd_r / math.sqrt(N), what=f"{what}.mean()")


@check("The simulated expected payoff is close to the exact 107.82", category="numerical", concept="prob.lotus",
       feedback="Apply the payoff rule to every simulated relative, then average the payoffs. Averaging the relatives "
       "first and then applying the rule gives the payoff of the average, which is a different and larger number.")
def expected(s):
    got = s.call("mc_expected_payoff", M, S, N, np.random.default_rng(20261204), 11.0, 0.70)
    expect.estimate(got, MEAN, SD / math.sqrt(N), what=f"mc_expected_payoff(0.06, 0.30, {N}, rng, 11.0, 0.70)")


@check("P(R < 0.70) is about 0.0824", concept="prob.pmf_pdf_cdf",
       feedback="R is below the barrier exactly when ln R is below ln(barrier), and ln R is normal with mean m and "
       "standard deviation s: a normal cdf.")
def below(s):
    expect.close(s.call("prob_below_barrier", M, S, 0.70), float(stats.lognorm(S, scale=math.exp(M)).cdf(0.70)),
                 kind="closed_form", what="prob_below_barrier(0.06, 0.30, 0.70)")
    expect.close(s.call("prob_below_barrier", 0.10, 0.24, 1.0), float(stats.norm.cdf(-0.10 / 0.24)), kind="closed_form",
                 what="prob_below_barrier(0.10, 0.24, 1.0)")


@check("The simulated share below the barrier agrees with the exact probability", category="numerical",
       concept="prob.pmf_pdf_cdf",
       feedback="About 8.2% of simulated relatives should fall below 0.70. If they do not, the simulation uses s as a "
       "variance, or adds the normal draws to 1 instead of exponentiating them.")
def below_sim(s):
    r, what = drawn(s, N, 20261205)
    p = float(stats.norm.cdf((math.log(0.70) - M) / S))
    expect.estimate((r < 0.70).mean(), p, math.sqrt(p * (1 - p) / N), what=f"({what} < 0.70).mean()")


@check("The payoff's 5% and 1% quantiles", concept="prob.pmf_pdf_cdf",
       feedback="The payoff never falls as R rises, so its q quantile is the payoff at R's q quantile, "
       "exp(m + s times the standard normal's q quantile). Below the barrier that is coupon + 100 R.")
def quantiles(s):
    for q in (0.05, 0.01):
        r_q = math.exp(M + S * stats.norm.ppf(q))
        expect.close(s.call("payoff_quantile", M, S, q, 11.0, 0.70), payoff(r_q), kind="closed_form",
                     what=f"payoff_quantile(0.06, 0.30, {q}, 11.0, 0.70)")


@check("Above the chance of ending below the barrier, the quantile is the full 111", category="edge",
       concept="prob.pmf_pdf_cdf",
       feedback="When R's q quantile is at or above the barrier, the payoff there is coupon plus 100: most quantiles of "
       "this payoff are the same number, which is what a capped payoff looks like.")
def capped(s):
    expect.close(s.call("payoff_quantile", M, S, 0.5, 11.0, 0.70), 111.0, kind="closed_form", what="payoff_quantile(0.06, 0.30, 0.5, 11.0, 0.70)")
    expect.close(s.call("payoff_quantile", M, S, 0.05, 8.0, 0.60), 108.0, kind="closed_form", what="payoff_quantile(0.06, 0.30, 0.05, 8.0, 0.60)")
