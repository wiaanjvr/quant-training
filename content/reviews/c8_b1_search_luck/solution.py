import math

import numpy as np


def best_sharpe_by_luck(
    n_strategies, n_periods, trials, rng, periods_per_year=12
):
    if min(n_strategies, n_periods - 1, trials, periods_per_year) <= 0:
        raise ValueError("All search dimensions and periods per year must be positive.")
    result = np.empty(trials)
    scale = math.sqrt(periods_per_year)
    for trial in range(trials):
        returns = rng.standard_normal((n_periods, n_strategies))
        result[trial] = np.max(
            returns.mean(axis=0) / returns.std(axis=0, ddof=1) * scale
        )
    return result


print(
    best_sharpe_by_luck(
        30, 65, 5, np.random.default_rng(20261226), 12
    )
)

