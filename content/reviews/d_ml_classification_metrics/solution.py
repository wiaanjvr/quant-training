def review_r_d_ml_classification_metrics(tp, fp, fn):
    """Recall Precision, recall, ROC and precision-recall curves with a direct private-wealth example."""
    if min(tp,fp,fn)<0 or tp+fp+fn==0: raise ValueError("confusion")
    return 2*tp/(2*tp+fp+fn)
