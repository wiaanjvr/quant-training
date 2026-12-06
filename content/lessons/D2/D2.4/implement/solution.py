def ridge_coefficients(x, y, penalty):
    """Solve ridge for a finite design matrix."""
    import numpy as np
    matrix = np.asarray(x, dtype=float)
    target = np.asarray(y, dtype=float)
    penalty = float(penalty)
    if matrix.ndim != 2 or target.ndim != 1 or len(matrix) != len(target) or not len(matrix) or penalty < 0:
        raise ValueError("x, y and penalty are invalid")
    if not np.isfinite(matrix).all() or not np.isfinite(target).all() or not np.isfinite(penalty):
        raise ValueError("all values must be finite")
    coefficients = np.linalg.solve(matrix.T @ matrix + penalty * np.eye(matrix.shape[1]), matrix.T @ target)
    return [round(float(value), 12) for value in coefficients]
