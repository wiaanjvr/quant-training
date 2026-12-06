import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def embedding_sensitivity(original, embeddings, neighbour_counts):
    a = _matrix(original, minimum_rows=2)
    if not embeddings or not neighbour_counts:
        raise ValueError("at least one embedding and neighbour count are required")
    results = []
    for embedding in embeddings:
        b = _matrix(embedding, minimum_rows=2)
        if len(b) != len(a):
            raise ValueError("embedding rows must align with the original rows")
        a_dist = np.linalg.norm(a[:, None] - a[None, :], axis=2)
        b_dist = np.linalg.norm(b[:, None] - b[None, :], axis=2)
        np.fill_diagonal(a_dist, np.inf); np.fill_diagonal(b_dist, np.inf)
        for k in neighbour_counts:
            if not isinstance(k, int) or not 1 <= k < len(a):
                raise ValueError("invalid neighbour count")
            ak = np.argsort(a_dist, kind="stable")[:, :k]
            bk = np.argsort(b_dist, kind="stable")[:, :k]
            mean = np.mean([len(set(left).intersection(right)) / k for left, right in zip(ak, bk)])
            results.append({"k": k, "mean_overlap": float(mean)})
    return {"results": results, "best_overlap": max(row["mean_overlap"] for row in results),
            "embeddings_checked": len(embeddings)}
