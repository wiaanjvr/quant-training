import math


def information_criteria(logliks, n_params, n):
    """AIC and BIC for each model, and the position each criterion prefers (lower is better)."""
    aic = [2 * k - 2 * ll for ll, k in zip(logliks, n_params)]
    bic = [k * math.log(n) - 2 * ll for ll, k in zip(logliks, n_params)]
    return {"aic": aic, "bic": bic, "best_aic": aic.index(min(aic)), "best_bic": bic.index(min(bic))}


print(information_criteria([210.0, 212.5, 214.0], [2, 2, 3], 120))
