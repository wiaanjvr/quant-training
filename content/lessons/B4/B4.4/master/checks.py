import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

_fund = pd.read_csv("fundamentals.csv")
_closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
_dps = _fund.pivot(index="ticker", columns="fiscal_year", values="dividend_per_share")
TRIALS = 2_000
ALPHA = 0.05


def cohort(year):
    payers = _dps.index[_dps[year - 1] > 0]
    start = _closes.index[_closes.index >= f"{year + 1}-03-01"][0]
    end = _closes.index[_closes.index < f"{year + 2}-03-01"][-1]
    returns = (_closes.loc[end, payers] / _closes.loc[start, payers] - 1).to_numpy()
    raised = (_dps.loc[payers, year] > _dps.loc[payers, year - 1]).to_numpy()
    return returns[raised], returns[~raised]


R23, O23 = cohort(2023)
R24, O24 = cohort(2024)


def p_value(s, a, b, label):
    got = s.call("difference_p_value", a, b)
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool) and 0 <= float(got) <= 1,
                f"`difference_p_value({label})` should return a p-value between 0 and 1, but it returned {short(got)}.")
    return float(got)


def rejection_rate(s, n_a, n_b, mean_a, sd_a, sd_b, tails, seed):
    """Share of TRIALS simulated pairs of groups for which the player's p-value is below ALPHA."""
    rng = np.random.default_rng(seed)
    if tails:
        a = mean_a + sd_a * rng.standard_t(4, (TRIALS, n_a)) / math.sqrt(2)
        b = sd_b * rng.standard_t(4, (TRIALS, n_b)) / math.sqrt(2)
    else:
        a = rng.normal(mean_a, sd_a, (TRIALS, n_a))
        b = rng.normal(0.0, sd_b, (TRIALS, n_b))
    fn = s.fn("difference_p_value")
    hits = 0
    for k in range(TRIALS):
        try:
            hits += float(fn(a[k], b[k])) < ALPHA
        except Exception as exc:  # noqa: BLE001
            expect.true(False, f"`difference_p_value` raised {type(exc).__name__} on simulated groups of {n_a} and {n_b}: {exc}")
    return hits / TRIALS


def at_most_alpha(rate, what):
    se = math.sqrt(ALPHA * (1 - ALPHA) / TRIALS)
    expect.true(rate <= ALPHA + 4 * se,
                f"{what}: the test rejected a true null in {rate:.1%} of {TRIALS:,} simulated comparisons, more than the "
                f"5% it promises (allowing for simulation error, at most {ALPHA + 4 * se:.1%}).")


@check("FY2023: a p-value of the right size, and the findings agree with it", concept="stat.p_values",
       feedback="Compare the raisers' returns with the others' with a two-sided test of equal means. FINDINGS must "
       "report what your own function gives on the cohort built as in the brief.")
def fy2023(s):
    p = p_value(s, R23, O23, "raisers_2023, others_2023")
    expect.true(0.30 <= p <= 0.60, f"`difference_p_value(raisers_2023, others_2023)` gave {p:.4f}; a two-sided test of "
                "equal means on this cohort gives a p-value of roughly 0.4.")
    found = s.findings({"difference_2023": "number", "p_value_2023": "number", "p_value_2024": "number",
                        "significant": "bool", "verdict": ("raisers outperform", "no evidence either way", "raisers underperform"),
                        "caveat": "text"})
    expect.close(found["difference_2023"], R23.mean() - O23.mean(), kind="closed_form", what='FINDINGS["difference_2023"]')
    expect.close(found["p_value_2023"], p, tol=1e-6, what='FINDINGS["p_value_2023"]')
    expect.close(found["p_value_2024"], p_value(s, R24, O24, "raisers_2024, others_2024"), tol=1e-6, what='FINDINGS["p_value_2024"]')


@check("The verdict follows from the p-values", concept="stat.null_alternative",
       feedback="Neither cohort rejects the null at 5%, so neither direction has evidence behind it.")
def verdict(s):
    found = s.findings({"difference_2023": "number", "p_value_2023": "number", "p_value_2024": "number",
                        "significant": "bool", "verdict": ("raisers outperform", "no evidence either way", "raisers underperform"),
                        "caveat": "text"})
    expect.true(not bool(found["significant"]), "`FINDINGS[\"significant\"]`: is either p-value below 0.05?")
    expect.true(found["verdict"] == "no evidence either way",
                "`FINDINGS[\"verdict\"]`: a verdict that one group outperforms needs a significant result pointing that way.")


@check("Swapping the groups leaves a two-sided p-value unchanged", category="edge", concept="stat.null_alternative",
       feedback="A two-sided test asks whether the means differ, not which is larger, so `difference_p_value(a, b)` and "
       "`difference_p_value(b, a)` must agree.")
def symmetric(s):
    expect.close(p_value(s, O24, R24, "others_2024, raisers_2024"), p_value(s, R24, O24, "raisers_2024, others_2024"),
                 kind="closed_form", what="difference_p_value(others_2024, raisers_2024)")


@check("An obvious difference gives a tiny p-value; lists are accepted", category="edge", concept="stat.t_tests",
       feedback="Two groups whose means are many standard errors apart should give a p-value close to zero. Accept plain "
       "lists as well as arrays, and leave them unchanged.")
def obvious(s):
    a = [0.10, 0.12, 0.11, 0.13, 0.09, 0.12, 0.11, 0.10]
    b = [0.01, -0.01, 0.00, 0.02, 0.01, -0.02, 0.00, 0.01, 0.02]
    expect.true(p_value(s, a, b, "eight high returns, nine low ones") < 0.001,
                "`difference_p_value` gave a p-value above 0.001 for two groups whose means are far apart.")
    s.expect_no_mutation("difference_p_value", list(a), list(b))


@check("Hidden check", hidden=True, category="numerical", concept="stat.type_errors",
       feedback="A hidden case runs thousands of comparisons with equal means, where the smaller group is also the more "
       "volatile. Your test rejected far more often than 5%: it is treating the two groups as if they shared one "
       "variance, which understates the uncertainty in the smaller group's mean.")
def unequal_spreads(s):
    at_most_alpha(rejection_rate(s, 40, 14, 0.0, 0.30, 0.45, False, 20261241), "Groups of 40 and 14 with unequal spreads")


@check("Hidden check", hidden=True, category="numerical", concept="stat.type_errors",
       feedback="A hidden case runs thousands of comparisons with equal means and fat-tailed returns. Your test rejected "
       "more often than the 5% it promises.")
def fat_tails(s):
    at_most_alpha(rejection_rate(s, 31, 23, 0.0, 0.35, 0.35, True, 20261242), "Fat-tailed groups of 31 and 23")


@check("Hidden check", hidden=True, category="numerical", concept="stat.null_alternative",
       feedback="A hidden case gives the groups very different means, sometimes with the first group higher and sometimes "
       "lower. Your test missed one direction most of the time: a two-sided test must detect a difference whichever "
       "way it runs.")
def power(s):
    for mean_a in (0.25, -0.25):
        rate = rejection_rate(s, 31, 23, mean_a, 0.30, 0.30, False, 20261243 if mean_a > 0 else 20261244)
        expect.true(rate >= 0.75, f"With a true difference of {mean_a:+.2f}, the test rejected in only {rate:.0%} of "
                    "simulated comparisons.")
