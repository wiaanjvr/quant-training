def review_r_d_ml_curse_of_dimensionality(numerator, denominator):
    """Recall The curse of dimensionality with a direct private-wealth example."""
    n=float(numerator); d=float(denominator)
    if d==0: raise ValueError("denominator")
    return n/d
