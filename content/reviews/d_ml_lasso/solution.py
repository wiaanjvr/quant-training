def review_r_d_ml_lasso(signal, penalty, x_square=1.0):
    """Recall Lasso and sparsity with a direct private-wealth example."""
    z=float(signal); p=float(penalty); d=float(x_square)
    if p<0 or d<=0: raise ValueError("soft threshold")
    return 0. if abs(z)<=p else (abs(z)-p)*(1 if z>0 else -1)/d
