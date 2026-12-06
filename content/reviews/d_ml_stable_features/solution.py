def review_r_d_ml_stable_features(numerator, denominator):
    """Recall Features that mean the same thing through time: ratios and ranks with a direct private-wealth example."""
    n=float(numerator); d=float(denominator)
    if d==0: raise ValueError("denominator")
    return n/d
