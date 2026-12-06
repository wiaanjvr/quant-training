def review_r_d_ml_baselines(candidate, baseline):
    """Recall Naive baselines first with a direct private-wealth example."""
    c=float(candidate); b=float(baseline)
    if not 0<=c<=1 or not 0<=b<=1: raise ValueError("scores")
    return c-b
