import math

import numpy as np

from qcheck import check, expect, short

MODEL = {"w_equity": 0.6, "mu_e": 0.07, "sd_e": 0.17, "mu_b": 0.035, "sd_b": 0.06, "rho": 0.2, "df": None}
LOWER = {**MODEL, "mu_e": 0.06, "mu_b": 0.025}
FAT = {**MODEL, "df": 5}
SAFE = {**MODEL, "w_equity": 0.3}
N = 100_000
KEYS = {"success", "standard_error", "median_ending", "mean_ending", "poor_start"}
# Success rates from 4,000,000 paths each (the author's reference) with their own standard errors.
TRUTH = {"base": (0.8485765, 0.000179), "lower": (0.7281965, 0.000222), "fat": (0.8496518, 0.000179),
         "spend": (0.7685623, 0.000211), "y35": (0.7461315, 0.000218), "safe": (0.9968483, 0.000028)}
POOR = 0.593709
FIELDS = {"success_probability": "number", "standard_error": "number", "median_ending_wealth": "number",
          "mean_ending_wealth": "number", "poor_start_success": "number", "lower_returns_success": "number",
          "fat_tails_success": "number", "higher_spending_success": "number",
          "headline": ("probability the money lasts", "average wealth left", "median wealth left"),
          "largest_sensitivity": ("lower returns", "fat tails", "higher spending"), "cannot_know": "text"}


def case(s, model, wealth, spending, years, inflation, seed, what):
    got = s.call("run_case", model, wealth, spending, years, inflation, N, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`{what}` should be a dict with the keys {sorted(KEYS)}, but it is {short(got)}.")
    return got


def near(got, name, what):
    p, ref = TRUTH[name]
    expect.estimate(got, p, math.sqrt(p * (1 - p) / N + ref**2), what=what)


@check("run_case: the five figures, reproducible from rng", concept="se.reproducibility",
       feedback="Chain Part 1 and Part 2: draw the returns from the `rng` you are given, run the paths, and summarise. The "
       "same seed must give the same figures and another seed different ones.")
def shape(s):
    case(s, MODEL, 3_000_000, 100_000, 30, 0.025, 20261202, "run_case(MODEL, 3_000_000, 100_000, 30, 0.025, 100_000, rng)")
    expect.true(not s.uses_global_random(within="run_case"), "`run_case` draws from global random state instead of `rng`.")
    s.expect_reproducible("run_case", MODEL, 3_000_000, 100_000, 30, 0.025, 2_000)


@check("Research's case: about 85%, and about 59% after a poor start", category="numerical", concept="prob.simulation",
       feedback="With research's model, the Pryces' plan lasts on about 84.9% of 100,000 paths, and on about 59% of those "
       "with a poor first five years. A larger gap means one of the briefing's rules has changed since Part 2.")
def base(s):
    got = case(s, MODEL, 3_000_000, 100_000, 30, 0.025, 20261203, "research's case")
    near(got["success"], "base", 'run_case(research\'s case)["success"]')
    expect.estimate(got["poor_start"], POOR, 1.1 * math.sqrt(POOR * (1 - POOR) / (N / 4)), what='run_case(research\'s case)["poor_start"]')


@check("The three sensitivities", category="numerical", concept="prob.common_distributions",
       feedback="Each variant changes one assumption and nothing else: both means a point lower; `df` 5 with the same "
       "standard deviations; spending of GBP 110,000. Expect about 73%, 85% and 77%.")
def sensitivities(s):
    near(case(s, LOWER, 3_000_000, 100_000, 30, 0.025, 20261204, "lower returns")["success"], "lower", "lower returns")
    near(case(s, FAT, 3_000_000, 100_000, 30, 0.025, 20261205, "fat tails")["success"], "fat", "fat tails")
    near(case(s, MODEL, 3_000_000, 110_000, 30, 0.025, 20261206, "higher spending")["success"], "spend", "higher spending")


@check("FINDINGS has exactly the keys the brief names", concept="prob.when_averages_fail",
       feedback="Build `FINDINGS` as a dict with the eleven keys in the brief: eight numbers, the two choices spelled "
       "exactly as listed, and `cannot_know` as a sentence or two of your own.")
def findings_shape(s):
    s.findings(FIELDS)


@check("Every figure in FINDINGS is what run_case gives for its case", concept="prob.monte_carlo_error",
       feedback="Compute each figure with `run_case`, 100,000 paths and a fresh `np.random.default_rng(20261201)` for each "
       "case, and copy nothing by hand: a reported number must reproduce from the code that made it.")
def findings_reproduce(s):
    found = s.findings(FIELDS)
    runs = {}
    for name, model, spending in (("base", MODEL, 100_000), ("lower", LOWER, 100_000), ("fat", FAT, 100_000), ("spend", MODEL, 110_000)):
        runs[name] = case(s, model, 3_000_000, spending, 30, 0.025, 20261201, f"the {name} case")
    pairs = (("success_probability", runs["base"]["success"]), ("standard_error", runs["base"]["standard_error"]),
             ("median_ending_wealth", runs["base"]["median_ending"]), ("mean_ending_wealth", runs["base"]["mean_ending"]),
             ("poor_start_success", runs["base"]["poor_start"]), ("lower_returns_success", runs["lower"]["success"]),
             ("fat_tails_success", runs["fat"]["success"]), ("higher_spending_success", runs["spend"]["success"]))
    for key, value in pairs:
        expect.close(found[key], value, kind="closed_form", what=f'FINDINGS["{key}"]')


@check("The headline is the probability that the money lasts", concept="prob.when_averages_fail",
       feedback="The Pryces asked whether their money will outlast them. The average wealth left is pulled up by the paths "
       "where markets were kind, and says nothing about the one path in seven where the money runs out.")
def headline(s):
    found = s.findings(FIELDS)
    expect.true(found["headline"] == "probability the money lasts",
                f'FINDINGS["headline"] is {found["headline"]!r}. Which figure answers the question the Pryces asked?')


@check("The largest sensitivity follows from the figures", concept="prob.monte_carlo_error",
       feedback="Compare each variant's odds with research's case and name the one that moved furthest. The moves are many "
       "standard errors apart, so the ranking is not simulation noise.")
def largest(s):
    found = s.findings(FIELDS)
    base_p = found["success_probability"]
    moved = {"lower returns": found["lower_returns_success"], "fat tails": found["fat_tails_success"],
             "higher spending": found["higher_spending_success"]}
    want = max(moved, key=lambda k: abs(moved[k] - base_p))
    expect.true(found["largest_sensitivity"] == want == "lower returns",
                f'FINDINGS["largest_sensitivity"] is {found["largest_sensitivity"]!r}, but your own figures moved furthest under {want!r}.')


@check("Hidden check", hidden=True, category="numerical", concept="prob.simulation",
       feedback="A hidden case runs another family's plan: a more cautious portfolio, other wealth and spending, a "
       "shorter horizon and lower inflation. `run_case` must use every argument it is given.")
def other_family(s):
    near(case(s, SAFE, 2_000_000, 60_000, 25, 0.02, 20261207, "another family")["success"], "safe", "another family")


@check("Hidden check", hidden=True, category="numerical", concept="fin.compounding",
       feedback="A hidden case runs the Pryces' plan over 35 years. A longer horizon means more years of inflated spending "
       "and should lower the odds, to about 75%.")
def longer(s):
    near(case(s, MODEL, 3_000_000, 100_000, 35, 0.025, 20261208, "35 years")["success"], "y35", "35 years")
