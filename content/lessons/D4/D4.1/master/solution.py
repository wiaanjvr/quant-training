import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def audit_kmeans(points, starts_by_k):
    x = _matrix(points, minimum_rows=2)
    if not isinstance(starts_by_k, dict) or not starts_by_k:
        raise ValueError("starts_by_k must map k to centroid starts")
    rows = []
    for k, starts in sorted(starts_by_k.items()):
        if not isinstance(k, int) or k < 1 or k > len(x):
            raise ValueError("each k must be an integer between one and n")
        arr = np.asarray(starts, dtype=float)
        if arr.ndim != 3 or arr.shape[1] != k or arr.shape[2] != x.shape[1]:
            raise ValueError("centroid dimensions do not match k and the data")
        best = None
        for c in arr:
            labels = np.argmin(((x[:, None, :] - c[None]) ** 2).sum(axis=2), axis=1)
            for _ in range(100):
                new_c = np.array([x[labels == j].mean(axis=0) if (labels == j).any() else c[j]
                                  for j in range(k)])
                new_labels = np.argmin(((x[:, None, :] - new_c[None]) ** 2).sum(axis=2), axis=1)
                c = new_c
                if np.array_equal(labels, new_labels):
                    labels = new_labels
                    break
                labels = new_labels
            inertia = float(((x - c[labels]) ** 2).sum())
            if best is None or inertia < best[0]:
                best = (inertia, labels.tolist(), c.tolist())
        sizes = [best[1].count(j) for j in range(k)]
        rows.append({"k": k, "inertia": best[0], "labels": best[1],
                     "centroids": best[2], "minimum_cluster": min(sizes)})
    selected = min(rows, key=lambda row: (abs(row["inertia"]) + 0.5 * row["k"]))
    return {"candidates": rows, "selected_k": selected["k"],
            "limitations": "A K-means partition is conditional on scaling, seed and the chosen feature period; it is not a client recommendation."}
