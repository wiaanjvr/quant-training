import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def kmeans_step(points, centres):
    x = _matrix(points)
    c = _matrix(centres)
    if x.shape[1] != c.shape[1]:
        raise ValueError("points and centres need the same number of columns")
    distances = ((x[:, None, :] - c[None, :, :]) ** 2).sum(axis=2)
    labels = np.argmin(distances, axis=1)
    updated = np.empty_like(c)
    for j in range(len(c)):
        members = x[labels == j]
        updated[j] = members.mean(axis=0) if len(members) else c[j]
    inertia = float(distances[np.arange(len(x)), labels].sum())
    return {"labels": labels.tolist(), "centroids": updated.tolist(), "inertia": inertia}
