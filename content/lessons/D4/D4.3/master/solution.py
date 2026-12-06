import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def audit_density_models(points, eps, min_samples, likelihoods, weights):
    x = _matrix(points)
    if eps <= 0 or not isinstance(min_samples, int) or min_samples < 1:
        raise ValueError("invalid DBSCAN settings")
    a = np.asarray(likelihoods, dtype=float)
    w = np.asarray(weights, dtype=float)
    if a.shape != (len(x), len(w)) or (w <= 0).any() or (a < 0).any():
        raise ValueError("mixture inputs have invalid dimensions or values")
    mass = a * w
    responsibilities = mass / mass.sum(axis=1, keepdims=True)
    distances = np.linalg.norm(x[:, None] - x[None, :], axis=2)
    neighbours = (distances <= eps).sum(axis=1)
    core = neighbours >= min_samples
    labels = np.where(core, 0, -1).tolist()
    ambiguous = int(((responsibilities.max(axis=1) < 0.65)).sum())
    return {"dbscan_labels": labels, "core_count": int(core.sum()),
            "responsibilities": responsibilities.tolist(), "ambiguous_count": ambiguous,
            "limitations": "A DBSCAN noise label is not fraud evidence, and a soft GMM boundary changes with scaling and covariance regularisation."}
