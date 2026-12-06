import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def neighbour_overlap(original, embedded, k):
    a = _matrix(original, minimum_rows=2)
    b = _matrix(embedded, minimum_rows=2)
    if len(a) != len(b) or not isinstance(k, int) or isinstance(k, bool) or not 1 <= k < len(a):
        raise ValueError("representations need equal rows and k must be valid")
    scores = []
    indices = []
    for rows, other in ((a, b), (b, a)):
        distances = np.linalg.norm(rows[:, None] - rows[None, :], axis=2)
        np.fill_diagonal(distances, np.inf)
        indices.append(np.argsort(distances, kind="stable")[:, :k])
    for row in range(len(a)):
        overlap = len(set(indices[0][row]).intersection(indices[1][row])) / k
        scores.append(float(overlap))
    return {"row_overlap": scores, "mean_overlap": float(np.mean(scores)),
            "original_neighbours": indices[0].tolist(),
            "embedded_neighbours": indices[1].tolist()}
