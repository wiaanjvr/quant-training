import numpy as np
import pandas as pd


def _p_value(t, observed, n_perm):
    return float((1 + np.sum(np.abs(t) >= abs(observed) - 1e-12)) / (n_perm + 1))


def permutation_test(a, b, statistic, n_perm, rng):
    """Two-sample permutation test: the observed statistic and its p-value from shuffled group labels."""
    first, second = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    observed = float(statistic(first[None, :], second[None, :])[0])
    rows = rng.permuted(np.tile(np.concatenate([first, second]), (n_perm, 1)), axis=1)
    return observed, _p_value(statistic(rows[:, : len(first)], rows[:, len(first):]), observed, n_perm)


def sign_flip_test(x, statistic, n_perm, rng):
    """One-sample sign-flip test: the observed statistic and its p-value from random sign patterns."""
    x = np.asarray(x, dtype=float)
    observed = float(statistic(x[None, :])[0])
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(x)))
    return observed, _p_value(statistic(signs * x), observed, n_perm)


def mean_gap(A, B):
    return A.mean(axis=1) - B.mean(axis=1)


def median_gap(A, B):
    return np.median(A, axis=1) - np.median(B, axis=1)


def cohort_tests(cohorts, fiscal_year, n_perm, rng):
    """Mean, median and mean-without-the-top-company permutation tests of raisers against the others."""
    cohort = cohorts[cohorts["fiscal_year"] == fiscal_year]

    def split(frame):
        return frame.loc[frame["raised"], "next_year_return"], frame.loc[~frame["raised"], "next_year_return"]

    raisers, others = split(cohort)
    gap, p_mean = permutation_test(raisers, others, mean_gap, n_perm, rng)
    med, p_median = permutation_test(raisers, others, median_gap, n_perm, rng)
    top = cohort["next_year_return"].idxmax()
    gap_without, p_without = permutation_test(*split(cohort.drop(index=top)), mean_gap, n_perm, rng)
    return {"mean_gap": gap, "p_mean": p_mean, "median_gap": med, "p_median": p_median,
            "top_company": cohort.loc[top, "ticker"], "gap_without_top": gap_without, "p_without_top": p_without}


def manager_sign_test(fund_levels, benchmark_levels, n_perm, rng):
    """Annualised mean monthly active return and its sign-flip p-value."""
    fund = fund_levels.resample("ME").last().pct_change()
    bench = benchmark_levels.resample("ME").last().pct_change()
    active = (fund - bench).dropna()
    observed, p = sign_flip_test(active, lambda X: X.mean(axis=1), n_perm, rng)
    return 12 * observed, p


cohorts = pd.read_csv("dividend_cohorts.csv")
for year in (2023, 2024):
    print(year, cohort_tests(cohorts, year, 20_000, np.random.default_rng(20261201)))
navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
print("Halberd", manager_sign_test(navs["HAEF"], index, 20_000, np.random.default_rng(20261201)))
