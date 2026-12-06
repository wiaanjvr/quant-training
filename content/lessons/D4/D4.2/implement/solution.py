import numpy as np

def linkage_distance(left, right, method="average"):
    a = np.asarray(left, dtype=float)
    b = np.asarray(right, dtype=float)
    if a.ndim != 1 or b.ndim != 1 or not len(a) or not len(b):
        raise ValueError("left and right must be non-empty one-dimensional distances")
    if not np.isfinite(a).all() or not np.isfinite(b).all() or (a < 0).any() or (b < 0).any():
        raise ValueError("distances must be finite and non-negative")
    pairs = np.concatenate((a, b))
    if method == "single":
        result = pairs.min()
    elif method == "complete":
        result = pairs.max()
    elif method == "average":
        result = pairs.mean()
    else:
        raise ValueError("method must be single, complete or average")
    return float(result)
