import numpy as np

def audit_serial_dependence(residuals, baseline_residuals, max_lag):
    y = np.asarray(residuals, dtype=float); b = np.asarray(baseline_residuals, dtype=float)
    if y.shape != b.shape or y.ndim != 1 or len(y) < 5 or not np.isfinite(y).all() or not np.isfinite(b).all():
        raise ValueError("residual vectors must be aligned and finite")
    def qstat(v):
        c = v - v.mean(); denom = float(c @ c)
        if denom <= 0: return 0.0, [0.0] * max_lag
        acf = [float(c[k:] @ c[:-k] / denom) for k in range(1, max_lag + 1)]
        return float(len(v)*(len(v)+2)*sum(a*a/(len(v)-k) for k,a in enumerate(acf,1))), acf
    if not isinstance(max_lag, int) or not 1 <= max_lag < len(y) - 1: raise ValueError("invalid lag")
    q, acf = qstat(y); bq, _ = qstat(b)
    return {"model_q": q, "baseline_q": bq, "model_acf": acf,
            "improves_white_noise": q < bq,
            "limitations": "White-noise tests depend on chosen lags and sample power; non-significance is not proof that a return is unpredictable."}
