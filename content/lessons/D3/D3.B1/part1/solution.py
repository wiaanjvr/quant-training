def watchlist_f2(tp, fp, fn, beta=2.0):
    """Rare-event metric for the the classifier bake-off project."""
    if min(tp,fp,fn)<0 or beta<=0: raise ValueError("confusion")
    b2=float(beta)**2; d=(1+b2)*tp+b2*fn+fp
    return (1+b2)*tp/d if d else 0.
