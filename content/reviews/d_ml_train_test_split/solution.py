def review_r_d_ml_train_test_split(training, testing):
    """Recall Train, validation and test sets with a direct private-wealth example."""
    if not training or not testing: raise ValueError("sets")
    if set(training)&set(testing): return False
    return True
