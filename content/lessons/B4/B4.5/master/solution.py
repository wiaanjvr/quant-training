import numpy as np
import pandas as pd
from scipy import stats


def discoveries(p_values, alpha=0.05):
    """Holm's step-down procedure: positions of the hypotheses rejected with family-wise error rate alpha.

    Controls the chance of any false discovery at alpha whatever the number of real effects.
    """
    p = np.asarray(p_values, dtype=float)
    n_tests = len(p)
    found = []
    for k, i in enumerate(np.argsort(p)):
        if p[i] > alpha / (n_tests - k):
            break
        found.append(int(i))
    return sorted(found)


def approx_power(edge, sd, n, alpha=0.05):
    critical = stats.norm.ppf(1 - alpha / 2)
    shift = edge * np.sqrt(n) / sd
    return stats.norm.cdf(shift - critical) + stats.norm.cdf(-shift - critical)


backtests = pd.read_csv("screen_backtests.csv").drop(columns="month")
costs = pd.read_csv("screen_rules.csv").set_index("rule_id")["annual_cost"]
p = pd.Series(stats.ttest_1samp(backtests, 0.0).pvalue, index=backtests.columns)
best = p.idxmin()

months = 2
while approx_power(0.02 / 12, 0.04 / np.sqrt(12), months) < 0.8:
    months += 1

FINDINGS = {
    "expected_false_positives": 40 * 0.05,
    "survivors": len(discoveries(p.to_numpy())),
    "best_rule": best,
    "best_rule_net": float(backtests[best].mean() * 12 - costs[best]),
    "months_needed": months,
    "evidence_of_edge": False,
    "caveat": "Thirty-six months give a test almost no power to see a realistic edge, so failing to find one is not "
              "evidence that none exists; and the correction only counts the tests that were written down.",
}
print(FINDINGS)
