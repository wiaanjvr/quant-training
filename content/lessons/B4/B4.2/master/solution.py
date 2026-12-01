import numpy as np
import pandas as pd


def no_skill_survivors(n_funds, years, fee, tracking_error, closure, rng):
    """Average annual active return of the survivors of a simulated industry with no skill.

    Each fund's active return each year is -fee + tracking_error x N(0, 1), drawn from `rng` as one
    (n_funds, years) array. A fund closes when the running sum of its active returns falls below `closure`.
    Returns the mean over the survivors' fund-years, or NaN if no fund survives.
    """
    active = -fee + tracking_error * rng.standard_normal((n_funds, years))
    alive = (active.cumsum(axis=1) >= closure).all(axis=1)
    if not alive.any():
        return float("nan")
    return float(active[alive].mean())


database = pd.read_csv("fund_database.csv")
database_average = float((database["fund_return"] - database["benchmark_return"]).mean())

rng = np.random.default_rng(20261201)
no_skill_average = no_skill_survivors(1_000_000, 10, 0.01, 0.05, -0.10, rng)
industries = np.array([no_skill_survivors(300, 10, 0.01, 0.05, -0.10, rng) for _ in range(2_000)])
no_skill_spread = float(industries.std(ddof=1))

FINDINGS = {
    "database_average": database_average,
    "no_skill_average": no_skill_average,
    "no_skill_spread": no_skill_spread,
    "explained_by_survivorship": bool(abs(database_average - no_skill_average) <= 2 * no_skill_spread),
    "limitations": "The benchmark assumes the archive's fee, tracking error and closure rule; it shows the average is "
                   "consistent with no skill, not that no individual manager has any.",
}
print(FINDINGS)
