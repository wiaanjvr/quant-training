def fit_line_by_gradient_descent(x, y, learning_rate, iterations):
    """Fit and trace a scaled regression."""
    import numpy as np
    features = np.asarray(x, dtype=float)
    targets = np.asarray(y, dtype=float)
    if features.ndim != 1 or targets.ndim != 1 or len(features) != len(targets) or len(features) < 2:
        raise ValueError("x and y must align")
    if learning_rate <= 0 or not isinstance(iterations, int) or iterations < 1 or not np.isfinite(features).all() or not np.isfinite(targets).all():
        raise ValueError("data and gradient settings must be valid")
    mean = float(features.mean())
    scale = float(features.std())
    if scale == 0:
        raise ValueError("x must vary")
    scaled = (features - mean) / scale
    intercept = 0.0
    scaled_slope = 0.0
    losses = []
    for _ in range(iterations):
        prediction = intercept + scaled_slope * scaled
        residual = prediction - targets
        intercept -= float(learning_rate) * float(residual.mean())
        scaled_slope -= float(learning_rate) * float((residual * scaled).mean())
        prediction = intercept + scaled_slope * scaled
        losses.append(float(.5 * np.mean((prediction - targets) ** 2)))
    original_slope = scaled_slope / scale
    original_intercept = intercept - original_slope * mean
    return {"intercept": round(float(original_intercept), 12), "slope": round(float(original_slope), 12), "losses": [round(value, 12) for value in losses]}
