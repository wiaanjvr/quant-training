def review_r_d_ml_calibration(predicted_rate, observed_rate):
    """Recall Probability calibration with a direct private-wealth example."""
    p=float(predicted_rate); o=float(observed_rate)
    if not 0<=p<=1 or not 0<=o<=1: raise ValueError("rates")
    return p-o
