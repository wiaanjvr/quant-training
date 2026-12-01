import numpy as np
import pandas as pd
from scipy import stats


def holm(p, alpha=0.05):
    """Holm's step-down procedure: flags for the hypotheses rejected with family-wise error rate alpha."""
    flags = np.zeros(len(p), dtype=bool)
    for k, i in enumerate(np.argsort(p)):
        if p[i] > alpha / (len(p) - k):
            break
        flags[i] = True
    return flags


def benjamini_hochberg(p, alpha=0.05):
    """Benjamini-Hochberg: flags for the hypotheses rejected with false discovery rate alpha."""
    order = np.argsort(p)
    n_tests = len(p)
    passing = np.nonzero(p[order] <= alpha * np.arange(1, n_tests + 1) / n_tests)[0]
    flags = np.zeros(n_tests, dtype=bool)
    if len(passing):
        flags[order[: passing[-1] + 1]] = True
    return flags


def screen_report(backtests, rules):
    """Gross and net annual edge, p-value and four rejection decisions for every rule in `backtests`."""
    returns = backtests.drop(columns="month")
    n_rules = returns.shape[1]
    p = stats.ttest_1samp(returns.to_numpy(), 0.0).pvalue
    gross = returns.mean().to_numpy() * 12
    cost = rules.set_index("rule_id")["annual_cost"].reindex(returns.columns).to_numpy()
    return pd.DataFrame({
        "gross_annual": gross,
        "net_annual": gross - cost,
        "p_value": p,
        "raw": p < 0.05,
        "bonferroni": p <= 0.05 / n_rules,
        "holm": holm(p),
        "bh": benjamini_hochberg(p),
    }, index=returns.columns)


def chance_discoveries(m, alpha=0.05):
    """Expected false positives and the probability of at least one, for m independent true nulls."""
    return m * alpha, 1 - (1 - alpha) ** m


backtests = pd.read_csv("screen_backtests.csv")
rules = pd.read_csv("screen_rules.csv")
report = screen_report(backtests, rules)
print(report.sort_values("p_value").head(4).round(4))
print("from forty useless rules:", chance_discoveries(40))
