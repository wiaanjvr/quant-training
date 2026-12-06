def review_r_d_ml_filter_wrapper_embedded(correlations, k):
    """Recall Filter, wrapper and embedded selection with a direct private-wealth example."""
    if not correlations or not isinstance(k,int) or k<1 or k>len(correlations): raise ValueError("selection")
    return [n for n,v in sorted(correlations.items(),key=lambda x:(-abs(float(x[1])),x[0]))[:k]]
