import numpy as np

def stationarity_diagnostics(values):
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or len(y) < 6 or not np.isfinite(y).all():
        raise ValueError("need at least six finite observations")
    first = np.diff(y); half = len(y) // 2
    denom = float(np.dot(first[:-1], first[:-1]))
    lag_one = float(np.dot(first[:-1], first[1:]) / denom) if denom > 0 else 0.0
    mean_change = float(abs(y[:half].mean() - y[half:].mean()))
    variance_ratio = float(np.var(y[half:]) / max(np.var(y[:half]), 1e-12))
    return {"first_difference": first.tolist(), "lag_one": lag_one,
            "half_mean_change": mean_change, "half_variance_ratio": variance_ratio}
