import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def local_outlier_scores(points, k):
    x = _matrix(points, minimum_rows=2)
    if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k < len(x):
        raise ValueError("k must be valid")
    d = np.linalg.norm(x[:, None] - x[None, :], axis=2); np.fill_diagonal(d, np.inf)
    neighbours = np.argsort(d, kind="stable")[:, :k]
    k_dist = np.sort(d, axis=1)[:, k - 1]
    reach = np.maximum(d[:, :, None], k_dist[None, :, None]) if False else None
    lrd = np.empty(len(x))
    for i in range(len(x)):
        mean_reach = np.mean([max(d[i, j], k_dist[j]) for j in neighbours[i]])
        lrd[i] = 1.0 / max(mean_reach, 1e-12)
    scores = np.array([np.mean(lrd[neighbours[i]]) / lrd[i] for i in range(len(x))])
    return {"scores": scores.tolist(), "rank_high_to_low": np.argsort(-scores, kind="stable").tolist(),
            "neighbours": neighbours.tolist()}
