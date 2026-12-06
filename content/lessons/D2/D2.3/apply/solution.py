def fit_polynomial_curve(x, y, degree):
    """Fit a polynomial without allowing unsupported degree."""
    import numpy as np
    x_values = np.asarray(x, dtype=float)
    y_values = np.asarray(y, dtype=float)
    if x_values.ndim != 1 or len(x_values) != len(y_values) or len(x_values) < degree + 1 or not isinstance(degree, int) or degree < 0:
        raise ValueError("degree and samples do not fit")
    if not np.isfinite(x_values).all() or not np.isfinite(y_values).all() or np.ptp(x_values) == 0:
        raise ValueError("values must be finite and x must vary")
    centred = x_values - x_values.mean()
    scaled = centred / np.max(np.abs(centred))
    matrix = np.vander(scaled, N=degree + 1, increasing=True)
    coefficients = np.linalg.lstsq(matrix, y_values, rcond=None)[0]
    rmse = float(np.sqrt(np.mean((y_values - matrix @ coefficients) ** 2)))
    return {"coefficients": [round(float(value), 12) for value in coefficients], "train_rmse": rmse, "support": [float(x_values.min()), float(x_values.max())]}
