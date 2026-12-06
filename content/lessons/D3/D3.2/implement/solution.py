def naive_bayes_log_odds(prior_one, likelihood_one, likelihood_zero):
    """Combine prior and feature likelihoods."""
    import math
    prior = float(prior_one)
    one = [float(value) for value in likelihood_one]
    zero = [float(value) for value in likelihood_zero]
    if not 0 < prior < 1 or len(one) != len(zero) or not one or any(not 0 < value <= 1 for value in one + zero):
        raise ValueError("prior and likelihoods must be valid probabilities")
    log_odds = math.log(prior / (1 - prior)) + sum(math.log(left / right) for left, right in zip(one, zero))
    if log_odds >= 0:
        probability = 1.0 / (1.0 + math.exp(-log_odds))
    else:
        exp_value = math.exp(log_odds)
        probability = exp_value / (1.0 + exp_value)
    return {"log_odds": log_odds, "probability": probability}
