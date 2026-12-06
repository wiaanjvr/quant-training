def review_r_d_ml_glm(counts, means):
    """Recall Link functions and the exponential family with a direct private-wealth example."""
    import math
    if not counts or len(counts)!=len(means): raise ValueError("counts")
    y=list(map(float,counts)); m=list(map(float,means))
    if any(x<0 or not x.is_integer() for x in y) or any(x<=0 for x in m): raise ValueError("Poisson")
    return 2*sum((v*math.log(v/u) if v else 0)-(v-u) for v,u in zip(y,m))
