from scipy import stats


def failures_outlook(prior_c, prior_d, failures, trades, next_trades):
    """Beta-binomial prediction of next period's failures from a Beta prior updated with this period's record."""
    dist = stats.betabinom(next_trades, prior_c + failures, prior_d + trades - failures)
    return {"expected": float(dist.mean()), "prob_three_or_more": float(dist.sf(2))}


print(failures_outlook(1, 49, 3, 120, 60))
