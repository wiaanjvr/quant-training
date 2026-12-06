import numpy as np

def anomaly_decision(model_scores, baseline_scores, reviewed_labels, capacity, minimum_lift):
    model = np.asarray(model_scores, dtype=float); baseline = np.asarray(baseline_scores, dtype=float)
    labels = np.asarray(reviewed_labels)
    if model.ndim != 1 or baseline.shape != model.shape or labels.shape != model.shape or not len(model):
        raise ValueError("vectors must be non-empty and aligned")
    if not np.isfinite(model).all() or not np.isfinite(baseline).all() or not np.isin(labels, [0, 1]).all():
        raise ValueError("invalid evidence")
    if not isinstance(capacity, int) or not 1 <= capacity <= len(model) or minimum_lift < 0 or minimum_lift > 1:
        raise ValueError("capacity or minimum_lift is invalid")
    mt = np.argsort(-model, kind="stable")[:capacity]; bt = np.argsort(-baseline, kind="stable")[:capacity]
    mp = float(labels[mt].sum() / capacity); bp = float(labels[bt].sum() / capacity); lift = mp - bp
    decision = "deploy" if lift >= minimum_lift and lift > 0 else ("shadow_monitor" if lift > 0 else "reject")
    return {"decision": decision, "model_precision": mp, "baseline_precision": bp, "lift": lift,
            "capacity": capacity,
            "limitations": "An anomaly queue ranks cases for review; a score is not fraud evidence and future base rates can differ."}
