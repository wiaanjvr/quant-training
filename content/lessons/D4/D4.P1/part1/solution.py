import numpy as np

def anomaly_evidence(model_scores, baseline_scores, reviewed_labels, capacity):
    model = np.asarray(model_scores, dtype=float)
    baseline = np.asarray(baseline_scores, dtype=float)
    labels = np.asarray(reviewed_labels)
    if model.ndim != 1 or baseline.ndim != 1 or labels.ndim != 1 or not len(model) or len(model) != len(baseline) or len(model) != len(labels):
        raise ValueError("all vectors must be non-empty and aligned")
    if not np.isfinite(model).all() or not np.isfinite(baseline).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError("scores must be finite and labels binary")
    if not isinstance(capacity, int) or not 1 <= capacity <= len(model):
        raise ValueError("capacity is invalid")
    model_order = np.argsort(-model, kind="stable")[:capacity]
    baseline_order = np.argsort(-baseline, kind="stable")[:capacity]
    model_precision = float(labels[model_order].sum() / capacity)
    baseline_precision = float(labels[baseline_order].sum() / capacity)
    return {"model_order": model_order.tolist(), "baseline_order": baseline_order.tolist(),
            "model_precision": model_precision, "baseline_precision": baseline_precision,
            "lift": model_precision - baseline_precision, "base_rate": float(labels.mean())}
