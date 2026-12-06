def review_r_d_ml_svm_margin(w_norm):
    """Recall Maximum-margin classifiers with a direct private-wealth example."""
    n=float(w_norm)
    if n<=0: raise ValueError("norm")
    return 2/n
