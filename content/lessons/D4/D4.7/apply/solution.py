import numpy as np


def _matrix(values, minimum_rows=1):
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[0] < minimum_rows or rows.shape[1] < 1:
        raise ValueError("expected a non-empty two-dimensional matrix")
    if not np.isfinite(rows).all():
        raise ValueError("all observations must be finite")
    return rows

def autoencoder_fold(normal_train, review, rank):
    train = _matrix(normal_train, minimum_rows=2)
    future = _matrix(review)
    if train.shape[1] != future.shape[1] or not isinstance(rank, int) or not 1 <= rank <= min(train.shape):
        raise ValueError("rank or matrix dimensions are invalid")
    mean = train.mean(axis=0)
    _, _, vt = np.linalg.svd(train - mean, full_matrices=False)
    loadings = vt[:rank]
    rebuilt = ((future - mean) @ loadings.T) @ loadings + mean
    error = np.linalg.norm(future - rebuilt, axis=1)
    training_rebuilt = ((train - mean) @ loadings.T) @ loadings + mean
    training_error = np.linalg.norm(train - training_rebuilt, axis=1)
    return {"review_errors": error.tolist(), "train_error_95": float(np.quantile(training_error, 0.95)),
            "training_mean": mean.tolist(), "rank": rank}
