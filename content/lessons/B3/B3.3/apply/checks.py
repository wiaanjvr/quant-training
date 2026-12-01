import numpy as np

from qcheck import check, expect, short

S, F, PRIOR = 0.75, 0.08, 0.02
N = 400_000


def bayes(prior, s, f):
    """From the 2 x 2 table of joint probabilities."""
    flag_bad, flag_ok = prior * s, (1 - prior) * f
    return flag_bad / (flag_bad + flag_ok)


def simulated(s, n, prior, seed):
    what = f"simulate_screen({n}, {prior}, 0.75, 0.08, rng)"
    out = s.call("simulate_screen", n, prior, S, F, rng=np.random.default_rng(seed))
    expect.true(isinstance(out, tuple) and len(out) == 2, f"`{what}` should return a tuple (misstated, flagged), but it returned {short(out)}.")
    m, f = out
    for name, arr in (("misstated", m), ("flagged", f)):
        expect.true(isinstance(arr, np.ndarray) and arr.shape == (n,) and arr.dtype == bool,
                    f"`{name}` from `{what}` should be a boolean NumPy array of length {n}, but it is {short(arr)}.")
    return m, f, what


@check("simulate_screen: two boolean arrays, reproducible from rng", concept="prob.simulation",
       feedback="Return a tuple of two boolean arrays, one entry per company, and draw every number from the `rng` "
       "you are given; `np.random....` uses hidden global state.")
def reproducible(s):
    expect.true(not s.uses_global_random(within="simulate_screen"),
                "`simulate_screen` draws from global random state instead of `rng`.")
    simulated(s, 1000, PRIOR, 20261202)
    s.expect_reproducible("simulate_screen", 2000, 0.3, S, F)


@check("The simulated truth and flags occur at the stated rates", category="numerical", concept="prob.simulation",
       feedback="Each company is misstated with probability base_rate. Then a misstated company is flagged with "
       "probability sensitivity and a sound one with probability false_positive_rate: the flag's chance depends on "
       "the company's own truth.")
def rates(s):
    m, f, what = simulated(s, N, PRIOR, 20261203)
    expect.estimate(m.mean(), PRIOR, np.sqrt(PRIOR * (1 - PRIOR) / N), what=f"misstated.mean() from {what}")
    k = int(m.sum())
    expect.estimate(f[m].mean(), S, np.sqrt(S * (1 - S) / k), what="flagged[misstated].mean()")
    expect.estimate(f[~m].mean(), F, np.sqrt(F * (1 - F) / (N - k)), what="flagged[~misstated].mean()")


@check("precision of a small, known population", concept="prob.conditional",
       feedback="Precision is P(misstated | flagged): among the flagged companies only, the share that are "
       "misstated. Dividing by every company, or by the misstated ones, answers a different question.")
def exact(s):
    m = np.array([True, False, False, True, False, False])
    f = np.array([True, True, False, False, True, True])
    expect.close(s.call("precision", m, f), 0.25, kind="closed_form", what="precision(misstated, flagged)")


@check("precision raises ValueError when nothing was flagged", category="edge", concept="prob.conditional",
       feedback="With no flagged companies there is nothing to condition on: raise ValueError rather than "
       "returning nan.")
def nothing_flagged(s):
    expect.raises(ValueError, s.fn("precision"), np.array([True, False]), np.array([False, False]),
                  what="precision(misstated, an array with no flags)")


@check("The simulated precision agrees with Bayes' theorem", category="numerical", concept="prob.bayes",
       feedback="Among the simulated flagged companies, about one in six should be misstated. If your rates are right "
       "and this is not, check that precision looks at the flagged companies, not the misstated ones.")
def agrees(s):
    for prior, seed in ((PRIOR, 20261204), (0.2, 20261205)):
        m, f, what = simulated(s, N, prior, seed)
        truth = bayes(prior, S, F)
        expect.estimate(s.call("precision", m, f), truth, np.sqrt(truth * (1 - truth) / int(f.sum())),
                        what=f"precision(*{what})")


@check("Expected flags for the sixty-company universe", concept="prob.base_rates",
       feedback="Expected counts are the number of companies times the probability of each route: base rate times "
       "sensitivity for true flags, one minus the base rate times the false-positive rate for false alarms.")
def sixty(s):
    got = s.call("expected_flags", 60, PRIOR, S, F)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`expected_flags(60, 0.02, 0.75, 0.08)` should be a tuple, but it is {short(got)}.")
    expect.close(got[0], 60 * PRIOR * S, kind="closed_form", what="expected_flags(60, 0.02, 0.75, 0.08)[0]")
    expect.close(got[1], 60 * (1 - PRIOR) * F, kind="closed_form", what="expected_flags(60, 0.02, 0.75, 0.08)[1]")


@check("The break-even base rate gives a posterior of exactly 0.5", concept="prob.base_rates",
       feedback="At the break-even, posterior odds are 1, so prior odds must be one over the likelihood ratio, "
       "false-positive rate over sensitivity. Convert those odds to a probability.")
def break_even(s):
    got = s.call("break_even_prior", S, F)
    expect.close(got, (F / S) / (1 + F / S), kind="closed_form", what="break_even_prior(0.75, 0.08)")
    expect.close(bayes(got, S, F), 0.5, kind="closed_form", what="the posterior at break_even_prior(0.75, 0.08)")
    other = s.call("break_even_prior", 0.9, 0.3)
    expect.close(bayes(other, 0.9, 0.3), 0.5, kind="closed_form", what="the posterior at break_even_prior(0.9, 0.3)")
