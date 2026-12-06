def fit_line_normal_equations(x, y):
    """Fit an OLS line with intercept."""
    import numpy as np
    features = np.asarray(x, dtype=float)
    targets = np.asarray(y, dtype=float)
    if features.ndim != 1 or targets.ndim != 1 or len(features) != len(targets) or len(features) < 2 or np.ptp(features) == 0:
        raise ValueError("x and y must be aligned vectors and x must vary")
    if not np.isfinite(features).all() or not np.isfinite(targets).all():
        raise ValueError("x and y must be finite")
    matrix = np.column_stack([np.ones(len(features)), features])
    coefficients = np.linalg.lstsq(matrix, targets, rcond=None)[0]
    return {"intercept": round(float(coefficients[0]), 12), "slope": round(float(coefficients[1]), 12)}
