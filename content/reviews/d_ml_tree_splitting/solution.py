def review_r_d_ml_tree_splitting(left, right):
    """Recall Impurity, information gain and recursive splitting with a direct private-wealth example."""
    if not left or not right: raise ValueError("children")
    def g(v): return 1-sum((v.count(x)/len(v))**2 for x in set(v))
    p=list(left)+list(right); n=len(p); c=len(left)/n*g(left)+len(right)/n*g(right); return g(p)-c
