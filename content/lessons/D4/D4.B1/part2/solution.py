import numpy as np

def map_client_book(scores, centroids, distance_limit):
    x = np.asarray(scores, dtype=float); c = np.asarray(centroids, dtype=float)
    if x.ndim != 2 or c.ndim != 2 or x.shape[1] != c.shape[1] or not len(x) or not len(c):
        raise ValueError("scores and centroids must be aligned non-empty matrices")
    if not np.isfinite(x).all() or not np.isfinite(c).all() or not np.isfinite(distance_limit) or distance_limit < 0:
        raise ValueError("inputs must be finite and distance_limit non-negative")
    distances = np.linalg.norm(x[:, None] - c[None, :], axis=2)
    labels = np.argmin(distances, axis=1); nearest = distances[np.arange(len(x)), labels]
    return {"labels": labels.tolist(), "nearest_distances": nearest.tolist(),
            "sizes": [int((labels == j).sum()) for j in range(len(c))],
            "drift": (nearest > distance_limit).tolist()}
