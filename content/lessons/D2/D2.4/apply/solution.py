def ridge_regularisation_path(x, y, penalties):
    """Build and compare a ridge path."""
    import numpy as np
    features = np.asarray(x, dtype=float)
    target = np.asarray(y, dtype=float)
    if features.ndim != 1 or len(features) != len(target) or not len(features) or not penalties:
        raise ValueError("x, y and penalties are invalid")
    if not np.isfinite(features).all() or not np.isfinite(target).all():
        raise ValueError("x and y must be finite")
    result = []
    denominator = float(features @ features)
    numerator = float(features @ target)
    for penalty in penalties:
        penalty = float(penalty)
        if penalty < 0 or not np.isfinite(penalty) or denominator + penalty == 0:
            raise ValueError("penalties must be finite and non-negative")
        coefficient = numerator / (denominator + penalty)
        residual = target - coefficient * features
        result.append({"penalty": penalty, "coefficient": coefficient, "train_mse": float(np.mean(residual ** 2))})
    return result
