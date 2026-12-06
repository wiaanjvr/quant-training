def review_r_d_ml_kfold(n, k):
    """Recall K-fold cross-validation with a direct private-wealth example."""
    if not isinstance(n,int) or not isinstance(k,int) or k<2 or n<k: raise ValueError("folds")
    q,r=divmod(n,k); out=[]; start=0
    for i in range(k):
        size=q+(i<r); out.append([start,start+size-1]); start+=size
    return out
