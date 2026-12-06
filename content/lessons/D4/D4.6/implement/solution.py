import numpy as np

def isolation_scores(path_lengths, normalisation):
    a = np.asarray(path_lengths, dtype=float)
    if a.ndim != 1 or not len(a) or not np.isfinite(a).all() or (a < 0).any():
        raise ValueError("path lengths must be a non-empty finite non-negative vector")
    if not np.isfinite(normalisation) or normalisation <= 0:
        raise ValueError("normalisation must be positive and finite")
    scores = np.power(2.0, -a / float(normalisation))
    return {"scores": scores.tolist(), "rank_high_to_low": np.argsort(-scores, kind="stable").tolist(),
            "normalisation": float(normalisation)}
