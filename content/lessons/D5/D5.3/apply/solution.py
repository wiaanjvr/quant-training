import numpy as np

def forecast_baseline_audit(actual, predictions, baseline):
    y = np.asarray(actual, dtype=float); p = np.asarray(predictions, dtype=float); b = np.asarray(baseline, dtype=float)
    if y.ndim != 1 or p.shape != y.shape or b.shape != y.shape or not len(y) or not all(np.isfinite(x).all() for x in (y,p,b)):
        raise ValueError("aligned finite vectors are required")
    model_mae = float(np.mean(np.abs(y-p))); baseline_mae = float(np.mean(np.abs(y-b)))
    skill = 1.0 - model_mae / baseline_mae if baseline_mae > 0 else (1.0 if model_mae == 0 else float("-inf"))
    return {"model_mae": model_mae, "baseline_mae": baseline_mae, "skill": skill,
            "beats_baseline": model_mae < baseline_mae}
