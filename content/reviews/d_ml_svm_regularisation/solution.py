def review_r_d_ml_svm_regularisation(w_norm):
    """Recall Soft margins and the C parameter with a direct private-wealth example."""
    n=float(w_norm)
    if n<=0: raise ValueError("norm")
    return 2/n
