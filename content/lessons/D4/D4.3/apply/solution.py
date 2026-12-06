import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def dbscan_labels(points, eps, min_samples):
    x = _matrix(points)
    if eps <= 0 or not isinstance(min_samples, int) or isinstance(min_samples, bool) or min_samples < 1:
        raise ValueError("eps must be positive and min_samples a positive integer")
    neighbours = [np.flatnonzero(np.linalg.norm(x - row, axis=1) <= eps) for row in x]
    core = np.array([len(group) >= min_samples for group in neighbours])
    labels = np.full(len(x), -1, dtype=int)
    cluster = 0
    for start in range(len(x)):
        if labels[start] != -1 or not core[start]:
            continue
        labels[start] = cluster
        queue = list(neighbours[start])
        seen = set(neighbours[start])
        while queue:
            point = queue.pop(0)
            if labels[point] == -1:
                labels[point] = cluster
            if core[point]:
                for nxt in neighbours[point]:
                    if int(nxt) not in seen:
                        seen.add(int(nxt))
                        queue.append(int(nxt))
        cluster += 1
    return {"labels": labels.tolist(), "clusters": cluster,
            "noise_count": int((labels == -1).sum())}
