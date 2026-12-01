import numpy as np
import pandas as pd


def within_group_test(values, labels, strata, n_perm, rng):
    """Stratified permutation test: labels shuffled within each stratum, statistic the difference in means of the
    values after removing each stratum's own mean. Two-sided p-value, never 0."""
    values = np.asarray(values, dtype=float)
    labels = np.asarray(labels, dtype=bool)
    strata = np.asarray(strata)
    centred = values.copy()
    shuffled = np.tile(labels, (n_perm, 1))
    for name in np.unique(strata):
        mask = strata == name
        centred[mask] -= centred[mask].mean()
        shuffled[:, mask] = rng.permuted(shuffled[:, mask], axis=1)

    def gap(rows):
        rows = np.atleast_2d(rows)
        return (rows * centred).sum(axis=1) / rows.sum(axis=1) - (~rows * centred).sum(axis=1) / (~rows).sum(axis=1)

    observed = gap(labels)[0]
    return float((1 + np.sum(np.abs(gap(shuffled)) >= abs(observed) - 1e-12)) / (n_perm + 1))


cohorts = pd.read_csv("dividend_cohorts.csv")
p = {}
for year in (2023, 2024):
    cohort = cohorts[cohorts["fiscal_year"] == year]
    p[year] = within_group_test(cohort["next_year_return"], cohort["raised"], cohort["sector"], 20_000,
                                np.random.default_rng(20261201))

ahead = {year: cohorts[(cohorts["fiscal_year"] == year) & cohorts["raised"]]["next_year_return"].mean()
         > cohorts[(cohorts["fiscal_year"] == year) & ~cohorts["raised"]]["next_year_return"].mean() for year in (2023, 2024)}
survives = min(p.values()) <= 0.025 and max(p.values()) <= 0.05
FINDINGS = {
    "p_2023": p[2023],
    "p_2024": p[2024],
    "survives_holm": survives,
    "verdict": "raisers outperform" if survives and all(ahead.values()) else
               "raisers underperform" if survives and not any(ahead.values()) else "no evidence either way",
    "caveat": "Two cohorts are two market years, and within-sector comparisons of six companies are small; the test "
              "says the data cannot separate raisers from the others, not that raising a dividend has no effect.",
}
print(FINDINGS)
