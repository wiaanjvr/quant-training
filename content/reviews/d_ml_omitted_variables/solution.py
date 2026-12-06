def review_r_d_ml_omitted_variables(numerator, denominator):
    """Recall Omitted variables and confounding with a direct private-wealth example."""
    n=float(numerator); d=float(denominator)
    if d==0: raise ValueError("denominator")
    return n/d
