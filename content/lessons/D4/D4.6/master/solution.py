import numpy as np

def audit_anomaly_queue(scores, reviewed_labels, capacity, baseline_scores):
    a = np.asarray(scores, dtype=float); b = np.asarray(baseline_scores, dtype=float)
    labels = np.asarray(reviewed_labels)
    if a.ndim != 1 or b.ndim != 1 or len(a) != len(b) or len(labels) != len(a) or not len(a):
        raise ValueError("scores and labels must align as vectors")
    if not np.isfinite(a).all() or not np.isfinite(b).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError("scores must be finite and labels binary")
    if not isinstance(capacity, int) or not 1 <= capacity <= len(a):
        raise ValueError("capacity must select between one and all records")
    model_order = np.argsort(-a, kind="stable")[:capacity]
    base_order = np.argsort(-b, kind="stable")[:capacity]
    model_precision = float(labels[model_order].sum() / capacity)
    base_precision = float(labels[base_order].sum() / capacity)
    return {"model_order": model_order.tolist(), "model_precision_at_capacity": model_precision,
            "baseline_precision_at_capacity": base_precision,
            "lift": model_precision - base_precision,
            "alert_capacity": capacity,
            "limitations": "Precision depends on the reviewed base rate and queue capacity; unlabelled high scores are not evidence of fraud."}
