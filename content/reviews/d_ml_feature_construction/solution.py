def review_r_d_ml_feature_construction(numerator, denominator):
    """Recall Constructing features from domain knowledge with a direct private-wealth example."""
    n=float(numerator); d=float(denominator)
    if d==0: raise ValueError("denominator")
    return n/d
