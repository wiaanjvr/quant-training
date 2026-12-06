def polynomial_basis(x, degree):
    """Construct a scaled polynomial basis."""
    import numpy as np
    values = np.asarray(x, dtype=float)
    if values.ndim != 1 or len(values) < 2 or not isinstance(degree, int) or isinstance(degree, bool) or degree < 0 or degree >= len(values):
        raise ValueError("degree must fit a one-dimensional sample")
    if not np.isfinite(values).all() or np.ptp(values) == 0:
        raise ValueError("x must be finite and varying")
    scaled = (values - values.mean()) / np.max(np.abs(values - values.mean()))
    return [[round(float(row ** power), 12) for power in range(degree + 1)] for row in scaled]
