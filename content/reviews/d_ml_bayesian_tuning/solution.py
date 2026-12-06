def review_r_d_ml_bayesian_tuning(candidate, baseline):
    """Recall Bayesian optimisation of hyperparameters in outline with a direct private-wealth example."""
    c=float(candidate); b=float(baseline)
    if not 0<=c<=1 or not 0<=b<=1: raise ValueError("scores")
    return c-b
