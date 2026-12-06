import numpy as np

def audit_hierarchy(distance_matrix, cut):
    d = np.asarray(distance_matrix, dtype=float)
    if d.ndim != 2 or d.shape[0] != d.shape[1] or len(d) < 2:
        raise ValueError("distance_matrix must be a square matrix")
    if not np.isfinite(d).all() or (d < 0).any() or not np.allclose(d, d.T, atol=1e-12):
        raise ValueError("distances must be finite, non-negative and symmetric")
    if not np.allclose(np.diag(d), 0.0) or cut <= 0:
        raise ValueError("the diagonal must be zero and cut must be positive")
    clusters = [{i} for i in range(len(d))]
    merges = []
    while len(clusters) > 1:
        pairs = [(max(d[a, b][np.asarray([True])]) if False else float(d[min(a), min(b)]), i, j)
                 for i, a in enumerate(clusters) for j, b in enumerate(clusters) if i < j
                 for a in [list(a)] for b in [list(b)]
                 if a]
        # Cross-cluster complete linkage makes the stated cut conservative.
        pairs = []
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                pairs.append((float(max(d[a, b] for a in clusters[i] for b in clusters[j])), i, j))
        height, i, j = min(pairs, key=lambda row: (row[0], row[1], row[2]))
        if height > cut:
            break
        left, right = clusters[i], clusters[j]
        merges.append({"left": sorted(left), "right": sorted(right), "height": height})
        clusters[i] = left | right
        clusters.pop(j)
    labels = np.empty(len(d), dtype=int)
    for label, cluster in enumerate(clusters):
        for item in cluster:
            labels[item] = label
    sizes = sorted(len(c) for c in clusters)
    return {"labels": labels.tolist(), "clusters": [sorted(c) for c in clusters],
            "merges": merges, "smallest_cluster": min(sizes),
            "limitations": "Complete-linkage structure is descriptive and sensitive to the return window and asynchronous observations."}
