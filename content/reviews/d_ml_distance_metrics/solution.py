def review_r_d_ml_distance_metrics(left, right, gamma):
    """Recall Distance metrics and the effect of scale with a direct private-wealth example."""
    import math
    if not left or len(left)!=len(right) or gamma<=0: raise ValueError("kernel")
    return math.exp(-float(gamma)*sum((float(a)-float(b))**2 for a,b in zip(left,right)))
