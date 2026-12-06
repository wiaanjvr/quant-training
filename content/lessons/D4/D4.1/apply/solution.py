import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def fit_kmeans(points, starts, max_iter=100):
    x = _matrix(points)
    starts_arr = np.asarray(starts, dtype=float)
    if max_iter < 1 or starts_arr.ndim != 3 or starts_arr.shape[0] < 1:
        raise ValueError("starts must contain at least one centroid matrix")
    if starts_arr.shape[2] != x.shape[1]:
        raise ValueError("centroids and points have incompatible dimensions")
    runs = []
    for c in starts_arr:
        labels = np.full(len(x), -1)
        for _ in range(int(max_iter)):
            distances = ((x[:, None, :] - c[None, :, :]) ** 2).sum(axis=2)
            new_labels = np.argmin(distances, axis=1)
            new_c = np.array([x[new_labels == j].mean(axis=0) if (new_labels == j).any() else c[j]
                              for j in range(len(c))])
            done = np.array_equal(new_labels, labels)
            labels, c = new_labels, new_c
            if done:
                break
        inertia = float(((x - c[labels]) ** 2).sum())
        runs.append((inertia, labels.tolist(), c.tolist()))
    best = min(runs, key=lambda row: row[0])
    return {"labels": best[1], "centroids": best[2], "inertia": best[0],
            "restarts": len(runs)}
