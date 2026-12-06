def review_r_d_ml_design_matrix(value, category, levels, interaction=False):
    """Recall The design matrix, dummy variables and interactions with a direct private-wealth example."""
    if category not in levels or not levels: raise ValueError("levels")
    x=float(value); d=[1. if category==v else 0. for v in levels[1:]]; return [1.,x]+d+([x*z for z in d] if interaction else [])
