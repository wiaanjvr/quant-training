def review_r_d_ml_selection_leakage(correlations, k):
    """Recall Selection inside the cross-validation loop with a direct private-wealth example."""
    if not correlations or not isinstance(k,int) or k<1 or k>len(correlations): raise ValueError("selection")
    return [n for n,v in sorted(correlations.items(),key=lambda x:(-abs(float(x[1])),x[0]))[:k]]
