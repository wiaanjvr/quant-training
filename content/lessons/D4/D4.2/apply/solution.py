import numpy as np

def correlation_distance(correlations):
    c = np.asarray(correlations, dtype=float)
    if c.ndim != 2 or c.shape[0] != c.shape[1] or not len(c):
        raise ValueError("correlations must be a non-empty square matrix")
    if not np.isfinite(c).all() or (c < -1.0 - 1e-12).any() or (c > 1.0 + 1e-12).any():
        raise ValueError("correlations must be finite and in [-1, 1]")
    if not np.allclose(c, c.T, atol=1e-12):
        raise ValueError("the correlation matrix must be symmetric")
    return np.sqrt(np.clip(2.0 * (1.0 - c), 0.0, None)).round(12).tolist()
