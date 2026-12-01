import numpy as np
import pandas as pd
from scipy import stats


def prob_beats_fee(mean_active, tracking_error, months, fee, prior_sd):
    """Posterior probability that the true annual alpha exceeds the fee: normal prior N(0, prior_sd^2), and the
    record's annualised mean with standard error tracking_error / sqrt(years), the tracking error taken as known."""
    standard_error = tracking_error / np.sqrt(months / 12)
    weight = prior_sd**2 / (prior_sd**2 + standard_error**2)
    mean = weight * mean_active
    sd = np.sqrt((1 - weight) * prior_sd**2)
    return float(stats.norm.sf(fee, mean, sd))


watch = pd.read_csv("watch_list.csv").set_index("fund")


def probabilities(prior_sd):
    return pd.Series({fund: prob_beats_fee(row["mean_active"], row["tracking_error"], row["months"], row["fee"], prior_sd)
                      for fund, row in watch.iterrows()})


p = probabilities(0.02)
leaders = {probabilities(tau).idxmax() for tau in (0.01, 0.02, 0.04)}
FINDINGS = {
    "top_by_record": watch["mean_active"].idxmax(),
    "top_by_evidence": p.idxmax(),
    "kittiwake_probability": p["Kittiwake Global Opportunities"],
    "funds_likely_worth_fee": int((p > 0.5).sum()),
    "robust_to_prior": len(leaders) == 1,
    "caveat": "The ranking assumes the tracking errors are known and the past process continues; the prior is the "
              "firm's choice, and a probability of beating a fee is not a forecast of next year's return.",
}
print(p.round(3))
print(FINDINGS)
