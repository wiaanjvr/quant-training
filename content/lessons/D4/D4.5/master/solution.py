import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def audit_embedding(original, embeddings, labels, neighbour_counts):
    a = _matrix(original, minimum_rows=3)
    labels = list(labels)
    if len(labels) != len(a) or not embeddings or not neighbour_counts:
        raise ValueError("labels must align and candidates cannot be empty")
    a_dist = np.linalg.norm(a[:, None] - a[None, :], axis=2); np.fill_diagonal(a_dist, np.inf)
    candidate_rows = []
    for seed, embedding in enumerate(embeddings):
        b = _matrix(embedding, minimum_rows=3)
        if len(b) != len(a):
            raise ValueError("embedding rows must align")
        b_dist = np.linalg.norm(b[:, None] - b[None, :], axis=2); np.fill_diagonal(b_dist, np.inf)
        overlaps = []
        for k in neighbour_counts:
            if not isinstance(k, int) or not 1 <= k < len(a):
                raise ValueError("invalid neighbour count")
            aa = np.argsort(a_dist, kind="stable")[:, :k]
            bb = np.argsort(b_dist, kind="stable")[:, :k]
            overlaps.append(float(np.mean([len(set(x).intersection(y)) / k for x, y in zip(aa, bb)])))
        candidate_rows.append({"seed_index": seed, "mean_overlap": float(np.mean(overlaps)),
                               "overlap_by_k": overlaps})
    selected = max(candidate_rows, key=lambda row: row["mean_overlap"])
    return {"candidates": candidate_rows, "selected_seed_index": selected["seed_index"],
            "label_pairs": len(set(labels)),
            "limitations": "A stable-looking picture is not a distance map; axes and apparent cluster density are not investment quantities."}
