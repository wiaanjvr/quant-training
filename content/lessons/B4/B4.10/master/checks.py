import math
from itertools import combinations

import numpy as np
import pandas as pd

from qcheck import check, expect, short

COHORTS = pd.read_csv("dividend_cohorts.csv")
FIELDS = {"p_2023": "number", "p_2024": "number", "survives_holm": "bool",
          "verdict": ("raisers outperform", "no evidence either way", "raisers underperform"), "caveat": "text"}
SIMS, PERMS = 500, 400


def confounded(seed, effect=0.0, tails=False):
    """SIMS universes of 10 sectors of 6 companies: sector effects, labels likelier in the sectors that did well, and
    an `effect` added to labelled values within their sectors."""
    rng = np.random.default_rng(seed)
    strata = np.repeat([f"S{i}" for i in range(10)], 6)
    sector = rng.normal(0, 0.3, (SIMS, 10))
    noise = (rng.standard_t(3, (SIMS, 60)) / math.sqrt(3)) * 0.2 if tails else rng.normal(0, 0.2, (SIMS, 60))
    labels = rng.random((SIMS, 60)) < 1 / (1 + np.exp(-4 * np.repeat(sector, 6, axis=1)))
    labels[labels.sum(axis=1) < 2, :2] = True
    labels[(~labels).sum(axis=1) < 2, -2:] = False
    return np.repeat(sector, 6, axis=1) + noise + effect * labels, labels, strata


def rejection_rate(s, values, labels, strata, label):
    fn = s.fn("within_group_test")
    rng = np.random.default_rng(20261345)
    hits = 0
    for k in range(SIMS):
        try:
            p = float(fn(values[k], labels[k], strata, PERMS, rng))
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`within_group_test` raised {type(exc).__name__} on a simulated universe ({label}): {exc}")
        hits += p < 0.05
    return hits / SIMS


def p_of(s, values, labels, strata, n_perm, seed, label):
    got = s.call("within_group_test", values, labels, strata, n_perm, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool) and 0 < float(got) <= 1,
                f"`within_group_test({label})` should return a p-value above 0 and at most 1, but it returned {short(got)}.")
    return float(got)


@check("One stratum: an ordinary permutation test", category="numerical", concept="stat.permutation_tests",
       feedback="With a single stratum, shuffling within strata is shuffling all the labels. Six labelled values that all "
       "lie above six others are as extreme as a split can be: only the real labelling and its mirror image are that far "
       "from zero, whatever the statistic, so the exact p-value is 2 / 924, about 0.002. Count every shuffle at least as "
       "extreme as the data.")
def one_stratum(s):
    # Statistic-free: for any statistic that ranks the most separated split (and its mirror) as the most extreme, the
    # exact p-value is 2 / C(12, 6). Independent of the player's choice of statistic.
    values = np.array([0.12, 0.08, 0.15, 0.11, 0.09, 0.13, 0.02, 0.05, -0.01, 0.04, 0.03, 0.06])
    labels = np.array([True] * 6 + [False] * 6)
    exact = 2 / len(list(combinations(range(12), 6)))
    got = p_of(s, values, labels, ["all"] * 12, 20_000, 20261346, "twelve values, one stratum, 20000, rng")
    expect.estimate(got, exact, math.sqrt(exact * (1 - exact) / 20_000) + 1 / 20_001, what="within_group_test(one stratum)")


@check("Reproducible, never zero, nothing changed", concept="se.reproducibility",
       feedback="Draw only from `rng`; count the data as one rearrangement so the p-value is never 0; work on copies.")
def basics(s):
    c = COHORTS[COHORTS["fiscal_year"] == 2023]
    args = (c["next_year_return"].to_numpy(), c["raised"].to_numpy(), c["sector"].to_numpy())
    one = p_of(s, *args, 500, 7, "fy2023, 500, rng")
    expect.true(one == p_of(s, *args, 500, 7, "fy2023, 500, same seed"), "The same seed gave a different p-value.")
    expect.true(not s.uses_global_random(), "Your code draws from global random state somewhere instead of from `rng`.")
    far = p_of(s, np.r_[np.arange(10.0) + 50, np.arange(10.0)], np.r_[[True] * 10, [False] * 10], ["x"] * 20, 999, 8, "groups far apart")
    expect.true(far > 0, "The p-value must never be 0.")
    copies = tuple(np.array(a, copy=True) for a in args)
    s.fn("within_group_test")(*copies, 100, np.random.default_rng(9))
    expect.true(all(np.array_equal(x, y) for x, y in zip(copies, args)), "`within_group_test` changed what it was given.")


@check("FINDINGS: the two cohorts", concept="stat.exchangeability",
       feedback="Run your function on each cohort with the sectors as strata, 20,000 rearrangements and a fresh "
       "default_rng(20261201) each. Within sectors, FY2023 shows nothing; FY2024's p-value is small but not tiny.")
def findings(s):
    found = s.findings(FIELDS)
    for year in (2023, 2024):
        c = COHORTS[COHORTS["fiscal_year"] == year]
        mine = p_of(s, c["next_year_return"].to_numpy(), c["raised"].to_numpy(), c["sector"].to_numpy(), 20_000, 20261201, f"fy{year}, sectors, 20000, default_rng(20261201)")
        expect.close(found[f"p_{year}"], mine, tol=1e-12, what=f'FINDINGS["p_{year}"] (your function, as specified)')
    # Sound within-sector statistics differ: differences in means give about 0.46 to 0.56 and 0.02 to 0.05, within-sector
    # ranks about 0.81 and 0.26. The bands only catch a test that is not run on the cohorts as specified.
    expect.true(0.2 <= found["p_2023"] <= 0.95, f'FINDINGS["p_2023"] = {found["p_2023"]:.3f} is far from what a within-sector test gives on FY2023 (about 0.5 for a difference in means).')
    expect.true(0.005 <= found["p_2024"] <= 0.4, f'FINDINGS["p_2024"] = {found["p_2024"]:.3f} is far from what a within-sector test gives on FY2024 (a few per cent for a difference in means).')


@check("Holm and the verdict follow from the p-values and the rule", concept="stat.multiple_testing",
       feedback="Holm for two tests: the smaller p-value must be at most 0.025 and the larger at most 0.05. The idea goes "
       "forward only if both pass with the raisers ahead in both cohorts; FY2023 does not pass at all.")
def verdict(s):
    found = s.findings(FIELDS)
    ps = sorted([found["p_2023"], found["p_2024"]])
    passes = ps[0] <= 0.025 and ps[1] <= 0.05
    expect.true(bool(found["survives_holm"]) == passes, f'`FINDINGS["survives_holm"]` is {found["survives_holm"]}, but your p-values say {passes}.')
    expect.true(found["verdict"] == "no evidence either way", f'`FINDINGS["verdict"]` is {found["verdict"]!r}. Does Eleanor\'s rule let either direction through?')


@check("Hidden check", hidden=True, category="numerical", concept="stat.exchangeability",
       feedback="A hidden case simulates universes where sectors differ and the labels cluster in the sectors that did "
       "well, with no effect within any sector. Your test rejected far more often than 5%: it lets labels move between "
       "sectors, so the sectors' own returns pass for an effect of the labels.")
def confounded_size(s):
    rate = rejection_rate(s, *confounded(20261341), "no effect within sectors")
    expect.true(rate <= 0.05 + 4 * math.sqrt(0.05 * 0.95 / SIMS), f"With no effect within sectors, the test rejected at 5% in {rate:.0%} of {SIMS} universes.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.permutation_tests",
       feedback="A hidden case uses fat-tailed returns, in sectors that differ, with no effect within any sector. Your test "
       "rejected far more often than 5%. A permutation test's size does not depend on the shape of the distribution, "
       "only on what is shuffled: check what your shuffle lets move between sectors.")
def tails_size(s):
    rate = rejection_rate(s, *confounded(20261342, tails=True), "fat tails, no effect")
    expect.true(rate <= 0.05 + 4 * math.sqrt(0.05 * 0.95 / SIMS), f"With fat tails and no effect, the test rejected in {rate:.0%} of {SIMS} universes.")


@check("Hidden check", hidden=True, category="numerical", concept="stat.permutation_tests",
       feedback="A hidden case gives labelled values a large advantage within their sectors in one set of universes and "
       "a large disadvantage in another. Your test missed one direction most of the time: shuffling within sectors is "
       "right, but the statistic must also compare within sectors, so that it is centred on zero when the null holds.")
def both_directions(s):
    for effect, seed in ((0.25, 20261343), (-0.25, 20261344)):
        rate = rejection_rate(s, *confounded(seed, effect=effect), f"effect {effect:+}")
        expect.true(rate >= 0.70, f"With a within-sector effect of {effect:+.2f}, the test found it in only {rate:.0%} of {SIMS} universes.")
