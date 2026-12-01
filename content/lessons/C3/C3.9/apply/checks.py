import copy

import numpy as np

import juniper_model as jm
from qcheck import check, expect, short

CENTRAL = {"growth": 0.07, "ebitda_margin": 0.175, "capex_pct": 0.0425, "wacc": 0.07, "terminal_growth": 0.0275}
KEYS = ["margin_of_safety", "p10", "p50", "p90", "prob_below_price"]


def bisect(f, low, high):
    f_low = f(low)
    for _ in range(200):
        mid = (low + high) / 2
        if (f(mid) > 0) == (f_low > 0):
            low, f_low = mid, f(mid)
        else:
            high = mid
    return (low + high) / 2


def implied(name, inputs=CENTRAL, price=jm.PRICE, low=0.0, high=0.4):
    return bisect(lambda x: jm.value_per_share(**{**inputs, name: x}) - price, low, high)


def sample(seed, n=5000):
    rng = np.random.default_rng(seed)
    return jm.value_per_share(rng.normal(0.07, 0.02, n), rng.normal(0.175, 0.012, n), rng.uniform(0.035, 0.05, n),
                              rng.uniform(0.06, 0.08, n), rng.uniform(0.02, 0.035, n))


def summary_of(s, values, price, what):
    result = s.call("price_in_distribution", values, price)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == KEYS, f"`{what}` should return a dict with the keys p10, p50, p90, prob_below_price "
                f"and margin_of_safety, but its keys are {short(sorted(result))}.")
    return result


@check("price_in_distribution: percentiles, share below and margin of safety on simulated values",
       concept="val.margin_of_safety",
       feedback="Percentiles as `np.percentile` computes them; the share of values strictly below the price; and "
       "`1 - price / p50`, which is negative when the price is above the median value.")
def juniper(s):
    values = sample(20261206)
    result = summary_of(s, values.copy(), jm.PRICE, "price_in_distribution(values, PRICE)")
    p10, p50, p90 = np.percentile(values, [10, 50, 90])
    for key, expected in [("p10", p10), ("p50", p50), ("p90", p90)]:
        expect.close(result[key], float(expected), rel=1e-12, what=f'price_in_distribution(values, PRICE)["{key}"]')
    expect.close(result["prob_below_price"], float(np.mean(values < jm.PRICE)), tol=1e-12, what='price_in_distribution(values, PRICE)["prob_below_price"]')
    expect.close(result["margin_of_safety"], float(1 - jm.PRICE / p50), rel=1e-12, what='price_in_distribution(values, PRICE)["margin_of_safety"]')


@check("A price above the median gives a negative margin of safety", concept="val.margin_of_safety",
       feedback="Margin of safety is one minus price over value. When the price exceeds the central value there is "
       "no cushion: the answer is negative, not its absolute value.")
def sign(s):
    values = np.array([80.0, 90.0, 100.0, 110.0, 120.0])
    result = summary_of(s, values, 125.0, "price_in_distribution([80, 90, 100, 110, 120], 125.0)")
    expect.close(result["margin_of_safety"], -0.25, tol=1e-12, what='price_in_distribution([80, ..., 120], 125.0)["margin_of_safety"]')
    expect.close(result["prob_below_price"], 1.0, tol=1e-12, what='price_in_distribution([80, ..., 120], 125.0)["prob_below_price"]')


@check("Values equal to the price are not below it", category="edge", concept="val.margin_of_safety",
       feedback="The share below the price counts values strictly below it: `<`, not `<=`.")
def strict(s):
    result = summary_of(s, np.array([90.0, 100.0, 100.0, 110.0]), 100.0, "price_in_distribution([90, 100, 100, 110], 100.0)")
    expect.close(result["prob_below_price"], 0.25, tol=1e-12, what='price_in_distribution([90, 100, 100, 110], 100.0)["prob_below_price"]')
    expect.close(result["margin_of_safety"], 0.0, tol=1e-12, what='price_in_distribution([90, 100, 100, 110], 100.0)["margin_of_safety"]')


@check("price_in_distribution does not change the values", category="quality", concept="val.monte_carlo_valuation",
       feedback="Sorting the array in place (`values.sort()`) changes the caller's simulation; `np.percentile` "
       "needs no sorting from you.")
def no_mutation_values(s):
    s.expect_no_mutation("price_in_distribution", sample(7, 500), jm.PRICE)


@check("reverse_dcf: the price implies about 13.2% growth on Tobias's central view", concept="val.margin_of_safety",
       feedback="Hold the other four inputs at the central view and find the growth at which the model's value "
       "equals the price: the root of value minus price, between `low` and `high`.")
def implied_growth(s):
    actual = s.call("reverse_dcf", jm.PRICE, dict(CENTRAL), "growth", 0.0, 0.3)
    expect.close(actual, implied("growth"), kind="numerical", what='reverse_dcf(PRICE, central, "growth", 0.0, 0.3)')


@check("reverse_dcf: the WACC and the margin the price implies", concept="val.value_drivers",
       feedback="The function must solve for whichever input `solve_for` names, passing it to the model by that name "
       "and keeping the other four from `inputs`.")
def implied_others(s):
    actual = s.call("reverse_dcf", jm.PRICE, dict(CENTRAL), "wacc", 0.03, 0.12)
    expect.close(actual, implied("wacc", low=0.03, high=0.12), kind="numerical", what='reverse_dcf(PRICE, central, "wacc", 0.03, 0.12)')
    actual = s.call("reverse_dcf", jm.PRICE, dict(CENTRAL), "ebitda_margin", 0.1, 0.4)
    expect.close(actual, implied("ebitda_margin", low=0.1, high=0.4), kind="numerical", what='reverse_dcf(PRICE, central, "ebitda_margin", 0.1, 0.4)')


@check("reverse_dcf works from other inputs and another price", concept="val.margin_of_safety",
       feedback="Nothing about the central view or today's price belongs inside the function.")
def other_inputs(s):
    actual = s.call("reverse_dcf", 100.0, dict(jm.NOTE), "terminal_growth", 0.0, 0.05)
    expect.close(actual, implied("terminal_growth", inputs=jm.NOTE, price=100.0, low=0.0, high=0.05), kind="numerical",
                 what='reverse_dcf(100.0, NOTE, "terminal_growth", 0.0, 0.05)')


@check("reverse_dcf raises ValueError when the price is not reached in the range", category="edge",
       concept="val.margin_of_safety",
       feedback="Compare the sign of value minus price at both ends before searching; if they agree, raise "
       "`ValueError`. A root-finder given a range with no root fails with its own error, or worse, returns an end.")
def not_reached(s):
    expect.raises(ValueError, s.fn("reverse_dcf"), jm.PRICE, dict(CENTRAL), "growth", 0.0, 0.10,
                  what='reverse_dcf(PRICE, central, "growth", 0.0, 0.10)')


@check("reverse_dcf does not change inputs", category="quality", concept="val.value_drivers",
       feedback="Build the trial inputs as a new dict, `{**inputs, solve_for: x}`, rather than writing into `inputs`.")
def no_mutation_inputs(s):
    s.expect_no_mutation("reverse_dcf", jm.PRICE, dict(CENTRAL), "growth", 0.0, 0.3)
