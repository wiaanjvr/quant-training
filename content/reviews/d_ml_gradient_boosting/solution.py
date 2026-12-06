def review_r_d_ml_gradient_boosting(current, weak, learning_rate):
    """Recall Boosting as gradient descent in function space with a direct private-wealth example."""
    r=float(learning_rate)
    if not 0<r<=1: raise ValueError("shrinkage")
    return float(current)+r*float(weak)
