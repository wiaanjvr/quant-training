def review_r_d_ml_feature_scaling(value, training_mean, training_sd):
    """Recall Scaling and encoding with a direct private-wealth example."""
    m=float(training_mean); sd=float(training_sd)
    if sd<=0: raise ValueError("scale")
    return (float(value)-m)/sd
