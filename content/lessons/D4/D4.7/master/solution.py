import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def audit_autoencoder(normal_train, validation, normal_validation, ranks):
    train = _matrix(normal_train, minimum_rows=2)
    valid = _matrix(validation)
    normal = _matrix(normal_validation)
    if train.shape[1] != valid.shape[1] or train.shape[1] != normal.shape[1] or not ranks:
        raise ValueError("matrix widths must align and ranks cannot be empty")
    mean = train.mean(axis=0)
    _, _, vt = np.linalg.svd(train - mean, full_matrices=False)
    candidates = []
    for rank in ranks:
        if not isinstance(rank, int) or not 1 <= rank <= min(train.shape):
            raise ValueError("rank is invalid")
        loadings = vt[:rank]
        normal_rebuilt = ((normal - mean) @ loadings.T) @ loadings + mean
        threshold = float(np.quantile(np.linalg.norm(normal - normal_rebuilt, axis=1), 0.95))
        errors = np.linalg.norm(valid - ((valid - mean) @ loadings.T @ loadings + mean), axis=1)
        candidates.append({"rank": rank, "threshold": threshold,
                           "validation_errors": errors.tolist(),
                           "alert_count": int((errors > threshold).sum())})
    selected = min(candidates, key=lambda row: (row["alert_count"], row["rank"]))
    return {"candidates": candidates, "selected_rank": selected["rank"],
            "limitations": "The threshold represents the fitted normal population and does not estimate filing-fault probability or justify an automatic rejection."}
