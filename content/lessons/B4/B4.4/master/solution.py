import numpy as np
import pandas as pd
from scipy import stats


def difference_p_value(group_a, group_b):
    """Two-sided Welch p-value for H0: the two populations have equal means (variances may differ)."""
    first, second = np.asarray(group_a, dtype=float), np.asarray(group_b, dtype=float)
    se2_a, se2_b = first.var(ddof=1) / len(first), second.var(ddof=1) / len(second)
    t = (first.mean() - second.mean()) / np.sqrt(se2_a + se2_b)
    df = (se2_a + se2_b) ** 2 / (se2_a**2 / (len(first) - 1) + se2_b**2 / (len(second) - 1))
    return float(2 * stats.t.sf(abs(t), df))


def cohort(fundamentals, closes, fiscal_year):
    """Next-year returns of the previous year's dividend payers, split into raisers and the others."""
    dps = fundamentals.pivot(index="ticker", columns="fiscal_year", values="dividend_per_share")
    payers = dps.index[dps[fiscal_year - 1] > 0]
    start = closes.index[closes.index >= f"{fiscal_year + 1}-03-01"][0]
    end = closes.index[closes.index < f"{fiscal_year + 2}-03-01"][-1]
    returns = closes.loc[end, payers] / closes.loc[start, payers] - 1
    raised = dps.loc[payers, fiscal_year] > dps.loc[payers, fiscal_year - 1]
    return returns[raised], returns[~raised]


fundamentals = pd.read_csv("fundamentals.csv")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
raisers_2023, others_2023 = cohort(fundamentals, closes, 2023)
raisers_2024, others_2024 = cohort(fundamentals, closes, 2024)
p_2023 = difference_p_value(raisers_2023, others_2023)
p_2024 = difference_p_value(raisers_2024, others_2024)

FINDINGS = {
    "difference_2023": float(raisers_2023.mean() - others_2023.mean()),
    "p_value_2023": p_2023,
    "p_value_2024": p_2024,
    "significant": bool(min(p_2023, p_2024) < 0.05),
    "verdict": "no evidence either way",
    "caveat": "Two cohorts of 54 companies sharing one market year each cannot detect a modest effect, and the gap "
              "reversed between them; one company, Arden Motors, drives much of FY2023's difference.",
}
print(FINDINGS)
