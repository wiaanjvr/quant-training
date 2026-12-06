def review_r_d_ml_gd_regression(coefficient, gradient, learning_rate):
    """Recall Fitting a regression by gradient descent with a direct private-wealth example."""
    r=float(learning_rate)
    if not 0<r<=1: raise ValueError("learning rate")
    return float(coefficient)-r*float(gradient)
