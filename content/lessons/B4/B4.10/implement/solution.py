import numpy as np
import pandas as pd


def _p_value(t, observed, n_perm):
    """Two-sided: the share of shuffles at least as far from zero as the observed value, counting the data as one."""
    return float((1 + np.sum(np.abs(t) >= abs(observed) - 1e-12)) / (n_perm + 1))


def permutation_test(a, b, statistic, n_perm, rng):
    """Two-sample permutation test: the observed statistic and its p-value from shuffled group labels."""
    first = np.asarray(a, dtype=float)
    second = np.asarray(b, dtype=float)
    observed = float(statistic(first[None, :], second[None, :])[0])
    rows = rng.permuted(np.tile(np.concatenate([first, second]), (n_perm, 1)), axis=1)
    t = statistic(rows[:, : len(first)], rows[:, len(first):])
    return observed, _p_value(t, observed, n_perm)


def sign_flip_test(x, statistic, n_perm, rng):
    """One-sample sign-flip test: the observed statistic and its p-value from random sign patterns."""
    x = np.asarray(x, dtype=float)
    observed = float(statistic(x[None, :])[0])
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(x)))
    return observed, _p_value(statistic(signs * x), observed, n_perm)


cohorts = pd.read_csv("dividend_cohorts.csv")
fy23 = cohorts[cohorts["fiscal_year"] == 2023]
gap, p = permutation_test(fy23.loc[fy23["raised"], "next_year_return"], fy23.loc[~fy23["raised"], "next_year_return"],
                          lambda A, B: A.mean(axis=1) - B.mean(axis=1), 20_000, np.random.default_rng(20261201))
print(f"FY2023: raisers minus others {gap:+.4f}, permutation p {p:.3f}")
