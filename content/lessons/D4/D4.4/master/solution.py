import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def audit_pca_pipeline(train, test, component_targets):
    a = _matrix(train, minimum_rows=2)
    b = _matrix(test)
    if a.shape[1] != b.shape[1] or not component_targets:
        raise ValueError("data widths differ or no component targets were supplied")
    mean = a.mean(axis=0)
    _, s, vt = np.linalg.svd(a - mean, full_matrices=False)
    candidates = []
    for k in component_targets:
        if not isinstance(k, int) or not 1 <= k <= min(a.shape):
            raise ValueError("component target is invalid")
        loadings = vt[:k]
        rebuilt = ((b - mean) @ loadings.T) @ loadings + mean
        mse = float(np.mean((b - rebuilt) ** 2))
        ratio = float((s[:k] ** 2).sum() / (s ** 2).sum()) if np.any(s) else 0.0
        candidates.append({"components": k, "test_reconstruction_mse": mse,
                           "train_explained_ratio": ratio})
    selected = min(candidates, key=lambda row: (row["test_reconstruction_mse"], row["components"]))
    return {"candidates": candidates, "selected_components": selected["components"],
            "mean_fitted_on_train": mean.tolist(),
            "limitations": "Choosing on test reconstruction would make the test part of model selection; the locked holdout is required for a final estimate."}
