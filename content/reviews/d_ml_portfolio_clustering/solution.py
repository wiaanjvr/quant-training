import math

def review_correlation_distance(correlation):
    """Concept recall: ml.portfolio_clustering."""
    if not -1<=correlation<=1: raise ValueError("correlation is invalid")
    return {"distance":math.sqrt(2*(1-float(correlation))),"nearest":abs(float(correlation)-1)<1e-12}
