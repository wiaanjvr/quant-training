import math

import numpy as np

from qcheck import check, expect, short


def values():
    rng = np.random.default_rng(20261130)
    return 10_000_000 * np.exp(rng.normal(-0.004, 0.14, (5_000, 10)).sum(axis=1))


def ref(v, floor):
    v = [float(x) for x in v]
    p = sum(1 for x in v if x < floor) / len(v)
    s = sorted(v)
    n = len(s)
    return {"p_below": p, "standard_error": math.sqrt(p * (1 - p) / n), "mean": sum(v) / n,
            "median": (s[(n - 1) // 2] + s[n // 2]) / 2}


@check("The share below the floor and its standard error", concept="prob.monte_carlo_error",
       feedback="The share is the mean of the indicators `values < floor`; its standard error is sqrt(p(1 - p) / n), with "
       "n the number of simulated outcomes.")
def share(s):
    got = s.call("summarise_outcomes", values(), 8_000_000)
    want = ref(values(), 8_000_000)
    expect.true(isinstance(got, dict) and set(got) == set(want), f"`summarise_outcomes(VALUES, 8_000_000)` should be a dict with the keys {sorted(want)}, but it is {short(got)}.")
    for key in ("p_below", "standard_error"):
        expect.close(got[key], want[key], kind="closed_form", what=f'summarise_outcomes(VALUES, 8_000_000)["{key}"]')


@check("The mean and the median of skewed outcomes", concept="prob.when_averages_fail",
       feedback="Report both: compounding skews ending values, so the mean sits above the median, the outcome of the "
       "typical path.")
def centre(s):
    got = s.call("summarise_outcomes", values(), 8_000_000)
    want = ref(values(), 8_000_000)
    for key in ("mean", "median"):
        expect.close(got[key], want[key], kind="closed_form", what=f'summarise_outcomes(VALUES, 8_000_000)["{key}"]')
    expect.true(got["mean"] > got["median"], "For these ending values the mean should be above the median.")


@check("An outcome exactly at the floor is not below it", category="edge", concept="prob.monte_carlo_error",
       feedback="Count only outcomes strictly below the floor, with `<`: an endowment worth exactly GBP 8 million has not "
       "fallen below GBP 8 million.")
def boundary(s):
    got = s.call("summarise_outcomes", [7.0, 8.0, 8.0, 9.0], 8.0)
    expect.close(got["p_below"], 0.25, kind="closed_form", what='summarise_outcomes([7.0, 8.0, 8.0, 9.0], 8.0)["p_below"]')
    expect.close(got["standard_error"], math.sqrt(0.25 * 0.75 / 4), kind="closed_form", what='summarise_outcomes([7.0, 8.0, 8.0, 9.0], 8.0)["standard_error"]')
