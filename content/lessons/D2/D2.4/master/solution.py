def select_ridge_penalty(x, y, candidates, baseline_validation_loss, tolerance):
    """Select a stable ridge penalty with paired validation evidence."""
    import numpy as np
    features = np.asarray(x, dtype=float)
    target = np.asarray(y, dtype=float)
    if features.ndim != 1 or len(features) != len(target) or not candidates or tolerance < 0:
        raise ValueError("fit sample or validation path is invalid")
    summaries = []
    for candidate in candidates:
        if set(candidate) != {"penalty", "validation_losses"} or not candidate["validation_losses"] or float(candidate["penalty"]) < 0:
            raise ValueError("candidate record is malformed")
        losses = [float(value) for value in candidate["validation_losses"]]
        summaries.append({"penalty": float(candidate["penalty"]), "mean": sum(losses) / len(losses), "folds": losses})
    best = min(item["mean"] for item in summaries)
    chosen = min((item for item in summaries if item["mean"] <= best + tolerance), key=lambda item: item["penalty"])
    denominator = float(features @ features) + chosen["penalty"]
    if denominator == 0 or not np.isfinite(features).all() or not np.isfinite(target).all():
        raise ValueError("ridge system must be finite and defined")
    coefficient = float(features @ target) / denominator
    return {"penalty": chosen["penalty"], "coefficient": coefficient, "mean_validation_loss": chosen["mean"], "path": summaries, "baseline_validation_loss": float(baseline_validation_loss)}
