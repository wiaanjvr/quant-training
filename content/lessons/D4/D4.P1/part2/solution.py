import numpy as np

def rank_anomalies(records, model_scores, baseline_scores, capacity):
    x = np.asarray(records, dtype=float)
    model = np.asarray(model_scores, dtype=float); baseline = np.asarray(baseline_scores, dtype=float)
    if x.ndim != 2 or not x.size or model.shape != (len(x),) or baseline.shape != (len(x),):
        raise ValueError("records and score vectors must align")
    if not np.isfinite(x).all() or not np.isfinite(model).all() or not np.isfinite(baseline).all():
        raise ValueError("inputs must be finite")
    if not isinstance(capacity, int) or not 1 <= capacity <= len(x):
        raise ValueError("capacity is invalid")
    median = np.median(x, axis=0); scale = np.percentile(x, 75, axis=0) - np.percentile(x, 25, axis=0)
    scale = np.where(scale > 0, scale, 1.0)
    standardised = (x - median) / scale
    model_order = np.argsort(-model, kind="stable")[:capacity]
    baseline_order = np.argsort(-baseline, kind="stable")[:capacity]
    reasons = np.argmax(np.abs(standardised[model_order]), axis=1).tolist()
    return {"order": model_order.tolist(), "scores": model[model_order].tolist(),
            "reason_features": reasons, "baseline_order": baseline_order.tolist(),
            "median": median.tolist(), "scale": scale.tolist()}
