"""Judging a broker's headline against every variation it tried."""
import numpy as np
import pandas as pd
from scipy import stats


def trial_table(trials, alpha=0.05):
    """t, two-sided p (t distribution, months - 1 df), and significance after Bonferroni and Holm, one row per trial."""
    n = trials["months"].to_numpy(float)
    t = trials["mean_ic"].to_numpy(float) / (trials["ic_sd"].to_numpy(float) / np.sqrt(n))
    p = 2 * stats.t.sf(np.abs(t), n - 1)
    m = len(p)
    holm = np.zeros(m, dtype=bool)
    for k, i in enumerate(np.argsort(p, kind="stable")):
        if p[i] <= alpha / (m - k):
            holm[i] = True
        else:
            break
    return pd.DataFrame({"t": t, "p": p, "bonferroni": p <= alpha / m, "holm": holm}, index=trials.index)


trials = pd.read_csv("broker_trials.csv")
table = trial_table(trials)
head = trials.index[trials["headline"]][0]
m = len(trials)
hurdle = stats.norm.ppf(1 - 0.05 / (2 * m))
detectable = (hurdle + stats.norm.ppf(0.8)) * trials.at[head, "ic_sd"] / np.sqrt(trials.at[head, "months"])

FINDINGS = {
    "headline_t": float(table.at[head, "t"]),
    "headline_p": float(table.at[head, "p"]),
    "headline_bonferroni_p": float(min(1.0, m * table.at[head, "p"])),
    "passing_unadjusted": int((table["p"] < 0.05).sum()),
    "expected_false_passes": 0.05 * m,
    "survive_holm": int(table["holm"].sum()),
    "detectable_ic": float(detectable),
    "confirmatory": False,
    "verdict": "no reliable evidence",
    "next_step": "Write a plan now for the one variation, with its mechanism and its failure result, and test it once on "
                 "months the broker never searched, at the hurdle for the variations the plan allows.",
}

report = f"""# The broker's founder note

## Findings
The headline variation ({trials.at[head, 'variant']}) has t = {FINDINGS['headline_t']:.2f} and p = {FINDINGS['headline_p']:.4f}
on its own, but it is the best of {m} variations: after Bonferroni's correction its p-value is
{FINDINGS['headline_bonferroni_p']:.3f}. {FINDINGS['passing_unadjusted']} variations pass at 5%, against
{FINDINGS['expected_false_passes']:.1f} expected from luck alone, and {FINDINGS['survive_holm']} survive Holm's procedure.
The note is exploratory, not evidence of a premium.

## Limitations
At the hurdle for {m} variations, the headline's sixty months could reliably detect only a mean IC above
{FINDINGS['detectable_ic']:.4f}, so a smaller founder effect is neither shown nor ruled out. The log is the broker's own
account of what it tried; variations it did not record would raise the hurdle further. Only a test written before
new data can confirm the idea.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(table.sort_values("p").head())
print(FINDINGS)
