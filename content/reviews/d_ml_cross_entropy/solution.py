def review_r_d_ml_cross_entropy(label, probability):
    """Recall Cross-entropy loss and maximum likelihood with a direct private-wealth example."""
    import math
    y=int(label); p=float(probability)
    if y not in (0,1) or not 0<p<1: raise ValueError("binary")
    return -(y*math.log(p)+(1-y)*math.log(1-p))
