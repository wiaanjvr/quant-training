import math

import numpy as np
from scipy import integrate, stats

from qcheck import check, expect, short


def note_payoffs(n, rng):
    r = np.exp(rng.normal(0.06, 0.30, n))
    return 11 + np.where(r >= 0.70, 100.0, 100 * r)


def venture_multiples(n, rng):
    return 1 + rng.pareto(1.5, n)


def note_moments():
    """Exact mean and standard deviation of the payoff by integration against the lognormal density."""
    density = stats.lognorm(0.30, scale=math.exp(0.06))
    above = density.sf(0.70)
    first = integrate.quad(lambda r: (11 + 100 * r) * density.pdf(r), 0, 0.70)[0] + 111 * above
    second = integrate.quad(lambda r: (11 + 100 * r) ** 2 * density.pdf(r), 0, 0.70)[0] + 111**2 * above
    return first, math.sqrt(second - first**2)


MEAN, SD = note_moments()


def ref_estimate(draw, n, seed):
    x = np.asarray(draw(n, np.random.default_rng(seed)), dtype=float)
    total = sum(x) / n
    return total, math.sqrt(sum((v - total) ** 2 for v in x) / (n - 1)) / math.sqrt(n)


def ref_spread(draw, sizes, repeats, seed):
    rng = np.random.default_rng(seed)
    out = []
    for n in sizes:
        means = sorted(float(np.asarray(draw(n, rng)).mean()) for _ in range(repeats))
        out.append(float(np.quantile(means, 0.75) - np.quantile(means, 0.25)))
    return out


def estimate(s, draw, n, seed, what):
    got = s.call("mc_estimate", draw, n, np.random.default_rng(seed))
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`{what}` should be a tuple (mean, standard_error), but it is {short(got)}.")
    return got


@check("mc_estimate: the mean of one call's draws, and sd / sqrt(n)", concept="prob.monte_carlo_error",
       feedback="Call `draw(n, rng)` once, average the draws, and divide their sample standard deviation (`ddof=1`) by "
       "the square root of n: the standard error of a mean of n independent draws.")
def one_call(s):
    want = ref_estimate(note_payoffs, 50_000, 20261202)
    got = estimate(s, note_payoffs, 50_000, 20261202, "mc_estimate(note_payoffs, 50_000, rng)")
    expect.close(got[0], want[0], kind="closed_form", what="mc_estimate(note_payoffs, 50_000, rng)[0]")
    expect.close(got[1], want[1], kind="closed_form", what="mc_estimate(note_payoffs, 50_000, rng)[1]")


@check("The standard error uses ddof=1", category="edge", concept="prob.monte_carlo_error",
       feedback="Estimate sigma with the sample standard deviation, dividing by n - 1, before dividing by sqrt(n). For "
       "the draws 0, 1, 2, 3 that gives sqrt(5/3) / 2, not sqrt(5/4) / 2.")
def ddof(s):
    got = estimate(s, lambda n, rng: np.arange(n, dtype=float), 4, 1, "mc_estimate(draws 0, 1, 2, 3)")
    expect.close(got[0], 1.5, kind="closed_form", what="mc_estimate(draws 0, 1, 2, 3)[0]")
    expect.close(got[1], math.sqrt(5 / 3) / 2, kind="closed_form", what="mc_estimate(draws 0, 1, 2, 3)[1]")


@check("200,000 draws of the note's payoff land within a few standard errors of the exact 107.82", category="numerical",
       concept="prob.lln",
       feedback="The mean of independent draws converges on the expected value; at 200,000 draws its standard error is "
       "about 0.024. A larger miss means the mean is not taken over the draws `draw` returned.")
def converges(s):
    got = estimate(s, note_payoffs, 200_000, 20261203, "mc_estimate(note_payoffs, 200_000, rng)")
    expect.estimate(got[0], MEAN, SD / math.sqrt(200_000), what="mc_estimate(note_payoffs, 200_000, rng)[0]")


@check("spread_by_size: the interquartile range of repeated estimates", concept="prob.monte_carlo_error",
       feedback="For each size in turn, make `repeats` estimates one after another, each the mean of its own call "
       "`draw(n, rng)`, then take the 0.75 quantile of the estimates less the 0.25 quantile.")
def spreads(s):
    got = s.call("spread_by_size", note_payoffs, [100, 900], 300, np.random.default_rng(20261204))
    expect.seq_close(list(got), ref_spread(note_payoffs, [100, 900], 300, 20261204), tol=1e-12,
                     what="spread_by_size(note_payoffs, [100, 900], 300, rng)")


@check("Sizes are handled in the order given", category="edge", concept="prob.monte_carlo_error",
       feedback="Return one spread per size in the order of `sizes`, drawing for each size in that same order, even when "
       "the sizes are not sorted.")
def order(s):
    got = s.call("spread_by_size", note_payoffs, [1600, 100], 50, np.random.default_rng(20261205))
    expect.seq_close(list(got), ref_spread(note_payoffs, [1600, 100], 50, 20261205), tol=1e-12,
                     what="spread_by_size(note_payoffs, [1600, 100], 50, rng)")


@check("convergence_rate: -0.5 for the square-root law", concept="prob.monte_carlo_error",
       feedback="Fit a straight line to log(spread) against log(size) by least squares and return its slope. A spread "
       "proportional to n to the power k gives exactly k.")
def slope(s):
    sizes = [100, 400, 1600, 6400]
    expect.close(s.call("convergence_rate", sizes, [3 / math.sqrt(n) for n in sizes]), -0.5, kind="closed_form",
                 what="convergence_rate(sizes, 3 / sqrt(sizes))")
    expect.close(s.call("convergence_rate", sizes, [n ** (-1 / 3) for n in sizes]), -1 / 3, kind="closed_form",
                 what="convergence_rate(sizes, sizes ** (-1/3))")
    noisy = [0.71, 0.33, 0.19, 0.08]
    expect.close(s.call("convergence_rate", sizes, noisy), float(stats.linregress(np.log(sizes), np.log(noisy)).slope),
                 kind="closed_form", what=f"convergence_rate(sizes, {noisy})")


@check("Hidden check", hidden=True, category="numerical", concept="prob.when_averages_fail",
       feedback="A hidden case measures the spread for the heavy-tailed venture multiple. The interquartile range is used "
       "because it exists even when the variance does not; the method must be the same for any `draw`.")
def heavy(s):
    got = s.call("spread_by_size", venture_multiples, [100, 1000], 200, np.random.default_rng(20261206))
    expect.seq_close(list(got), ref_spread(venture_multiples, [100, 1000], 200, 20261206), tol=1e-12, what="venture multiples")


@check("Hidden check", hidden=True, category="quality", concept="se.reproducibility",
       feedback="A hidden case checks that both simulation functions draw only through the `draw` function and the `rng` "
       "they are given, so that a seed reproduces every number and another seed changes them.")
def reproducible(s):
    for name in ("mc_estimate", "spread_by_size"):
        expect.true(not s.uses_global_random(within=name), f"`{name}` draws from global random state.")
    s.expect_reproducible("mc_estimate", note_payoffs, 1000)
    s.expect_reproducible("spread_by_size", venture_multiples, [50, 200], 20)
