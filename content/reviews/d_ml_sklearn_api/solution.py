def review_r_d_ml_sklearn_api(training, testing):
    """Recall The scikit-learn estimator interface with a direct private-wealth example."""
    if not training or not testing: raise ValueError("sets")
    if set(training)&set(testing): return False
    return True
