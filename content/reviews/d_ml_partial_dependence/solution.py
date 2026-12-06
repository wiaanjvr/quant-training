def review_r_d_ml_partial_dependence(predictions):
    """Recall Partial dependence and individual conditional expectation with a direct private-wealth example."""
    if not predictions: raise ValueError("grid")
    return sum(map(float,predictions))/len(predictions)
