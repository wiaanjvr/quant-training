def review_r_d_ml_logistic_regression(log_odds):
    """Recall Logistic regression and log-odds with a direct private-wealth example."""
    import math
    z=float(log_odds); return 1/(1+math.exp(-z))
