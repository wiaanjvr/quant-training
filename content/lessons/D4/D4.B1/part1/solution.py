import numpy as np

def client_representation(rows, components):
    x = np.asarray(rows, dtype=float)
    if x.ndim != 2 or len(x) < 2 or x.shape[1] < 1 or not np.isfinite(x).all():
        raise ValueError("rows must be a finite non-empty matrix")
    if not isinstance(components, int) or not 1 <= components <= min(x.shape):
        raise ValueError("components is invalid")
    mean = x.mean(axis=0); _, _, vt = np.linalg.svd(x - mean, full_matrices=False)
    loadings = vt[:components]; scores = (x - mean) @ loadings.T
    rebuilt = scores @ loadings + mean
    return {"scores": scores.tolist(), "loadings": loadings.tolist(), "train_mean": mean.tolist(),
            "reconstruction_mse": float(np.mean((x - rebuilt) ** 2))}
