def review_r_d_ml_class_imbalance(tp, fp, fn):
    """Recall Class imbalance, thresholds and the cost of errors with a direct private-wealth example."""
    if min(tp,fp,fn)<0 or tp+fp+fn==0: raise ValueError("confusion")
    return 2*tp/(2*tp+fp+fn)
