import numpy as np

def gmm_responsibilities(likelihoods, weights):
    a = np.asarray(likelihoods, dtype=float)
    w = np.asarray(weights, dtype=float)
    if a.ndim != 2 or w.ndim != 1 or a.shape[1] != len(w) or not len(a):
        raise ValueError("likelihoods and weights have incompatible dimensions")
    if not np.isfinite(a).all() or not np.isfinite(w).all() or (a < 0).any() or (w <= 0).any() or w.sum() <= 0:
        raise ValueError("likelihoods must be non-negative and weights positive and finite")
    weighted = a * w
    totals = weighted.sum(axis=1)
    if (totals <= 0).any():
        raise ValueError("every observation needs positive mixture mass")
    return (weighted / totals[:, None]).tolist()
