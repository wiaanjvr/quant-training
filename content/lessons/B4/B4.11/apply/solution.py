import numpy as np
import pandas as pd
from scipy import stats


def normal_posterior(prior_mean, prior_sd, estimate, standard_error):
    precision = 1 / prior_sd**2 + 1 / standard_error**2
    return (prior_mean / prior_sd**2 + estimate / standard_error**2) / precision, precision**-0.5


def alpha_posterior(record, prior_mean, prior_sd, fee, level):
    """Posterior for the annual alpha from monthly returns, with a normal prior and a known tracking error."""
    active = (record["fund_return"] - record["benchmark_return"]).to_numpy(dtype=float)
    estimate = 12 * active.mean()
    se = active.std(ddof=1) * np.sqrt(12) / np.sqrt(len(active) / 12)
    mean, sd = normal_posterior(prior_mean, prior_sd, estimate, se)
    tail = (1 - level) / 2
    return {"estimate": float(estimate), "standard_error": float(se), "prior_weight": float(se**2 / (se**2 + prior_sd**2)),
            "posterior_mean": float(mean), "posterior_sd": float(sd),
            "low": float(stats.norm.ppf(tail, mean, sd)), "high": float(stats.norm.ppf(1 - tail, mean, sd)),
            "prob_above_fee": float(stats.norm.sf(fee, mean, sd))}


def hit_rate_posterior(record, prior_successes, prior_failures, level):
    """Beta posterior for the share of months the fund beats its benchmark."""
    hits = int((record["fund_return"] > record["benchmark_return"]).sum())
    months = len(record)
    wins, misses = prior_successes + hits, prior_failures + months - hits
    tail = (1 - level) / 2
    return {"hits": hits, "months": months, "posterior_mean": wins / (wins + misses),
            "low": float(stats.beta.ppf(tail, wins, misses)), "high": float(stats.beta.ppf(1 - tail, wins, misses)),
            "prob_above_half": float(stats.beta.sf(0.5, wins, misses))}


def prior_sensitivity(record, prior_sds, fee):
    """Posterior mean and probability of beating the fee under each prior standard deviation (prior mean 0)."""
    rows = {}
    for tau in prior_sds:
        result = alpha_posterior(record, 0.0, tau, fee, 0.95)
        rows[tau] = {"posterior_mean": result["posterior_mean"], "prob_above_fee": result["prob_above_fee"]}
    return pd.DataFrame.from_dict(rows, orient="index")


record = pd.read_csv("kittiwake_record.csv")
print(alpha_posterior(record, 0.0, 0.02, 0.015, 0.95))
print(hit_rate_posterior(record, 10, 10, 0.95))
print(prior_sensitivity(record, [0.01, 0.02, 0.04], 0.015).round(4))
