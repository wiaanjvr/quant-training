def review_r_d_ml_basis_expansion(x, degree):
    """Recall Polynomial and spline basis expansions with a direct private-wealth example."""
    if not isinstance(degree,int) or degree<0: raise ValueError("basis")
    z=float(x); return [z**i for i in range(degree+1)]
