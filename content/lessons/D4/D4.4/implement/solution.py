import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def pca_reconstruct(rows, components):
    x = _matrix(rows, minimum_rows=2)
    if not isinstance(components, int) or isinstance(components, bool) or not 1 <= components <= min(x.shape):
        raise ValueError("components must fit the matrix rank")
    mean = x.mean(axis=0)
    _, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    loadings = vt[:components]
    scores = (x - mean) @ loadings.T
    reconstructed = scores @ loadings + mean
    total = float((s * s).sum())
    explained = float((s[:components] * s[:components]).sum() / total) if total > 0 else 0.0
    return {"scores": scores.round(12).tolist(), "reconstructed": reconstructed.round(12).tolist(),
            "explained_ratio": explained}
