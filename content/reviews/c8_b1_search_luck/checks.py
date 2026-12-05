import math

import numpy as np

from qcheck import check, expect, short


def reference(n_strategies, n_periods, trials, seed, periods=12):
    rng = np.random.default_rng(seed)
    result = []
    for _ in range(trials):
        returns = rng.standard_normal((n_periods, n_strategies))
        result.append(
            np.max(
                returns.mean(axis=0)
                / returns.std(axis=0, ddof=1)
                * math.sqrt(periods)
            )
        )
    return np.asarray(result)


@check(
    "The search is the whole matrix and the winner is its maximum",
    concept="qr.data_snooping",
    feedback="Each trial contains n_strategies paths and the same n_periods; keep the largest annualised sample Sharpe, not a selected column number.",
)
def exact(s):
    seed = 20261226
    got = s.call(
        "best_sharpe_by_luck",
        6,
        24,
        8,
        np.random.default_rng(seed),
        12,
    )
    expect.true(
        isinstance(got, np.ndarray) and got.ndim == 1 and len(got) == 8,
        f"Return one 1D NumPy array of trials; got {short(got)}.",
    )
    expect.seq_close(got, reference(6, 24, 8, seed), tol=1e-12, what="best_sharpe_by_luck")


@check(
    "The supplied generator reproduces the run",
    concept="stat.multiple_testing",
    feedback="Use only rng for the standard-normal matrices. The same fresh seed must reproduce all draws.",
)
def reproducible(s):
    a = s.call(
        "best_sharpe_by_luck",
        5,
        20,
        4,
        np.random.default_rng(20261227),
        252,
    )
    b = s.call(
        "best_sharpe_by_luck",
        5,
        20,
        4,
        np.random.default_rng(20261227),
        252,
    )
    expect.seq_close(a, b, tol=0, what="same-seed search luck")
    expect.true(
        not s.uses_global_random(within="best_sharpe_by_luck"),
        "Draws come from global state; use rng.standard_normal.",
    )


@check(
    "Another frequency annualises by the supplied period count",
    category="numerical",
    concept="qr.data_snooping",
    feedback="Multiply the per-period sample Sharpe by sqrt(periods_per_year); monthly and daily scales are different arguments, not constants.",
)
def annualisation(s):
    seed = 20261228
    got = s.call(
        "best_sharpe_by_luck",
        4,
        30,
        6,
        np.random.default_rng(seed),
        252,
    )
    expect.seq_close(got, reference(4, 30, 6, seed, 252), tol=1e-12)


@check(
    "Invalid dimensions are rejected",
    category="edge",
    concept="stat.multiple_testing",
    feedback="Sample standard deviation needs at least two periods; strategies, trials and periods per year must all be positive.",
)
def invalid(s):
    for args in (
        (0, 10, 2, np.random.default_rng(1)),
        (2, 1, 2, np.random.default_rng(1)),
        (2, 10, 0, np.random.default_rng(1)),
    ):
        expect.raises(ValueError, s.fn("best_sharpe_by_luck"), *args)
