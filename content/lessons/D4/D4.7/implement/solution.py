import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def linear_reconstruction(rows, rank):
    x = _matrix(rows, minimum_rows=2)
    if not isinstance(rank, int) or isinstance(rank, bool) or not 1 <= rank <= min(x.shape):
        raise ValueError("rank must fit the matrix")
    mean = x.mean(axis=0)
    u, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    reconstructed = (u[:, :rank] * s[:rank]) @ vt[:rank] + mean
    errors = np.linalg.norm(x - reconstructed, axis=1)
    return {"reconstructed": reconstructed.round(12).tolist(), "errors": errors.round(12).tolist(),
            "mean_error": float(errors.mean()), "rank": rank}
