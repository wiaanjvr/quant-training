def review_r_d_ml_shrinkage_early_stopping(current, weak, learning_rate):
    """Recall Learning rate, tree depth and early stopping with a direct private-wealth example."""
    r=float(learning_rate)
    if not 0<r<=1: raise ValueError("shrinkage")
    return float(current)+r*float(weak)
