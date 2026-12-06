import numpy as np

def acf_diagnostics(values, max_lag):
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or len(y) < 5 or not np.isfinite(y).all():
        raise ValueError("series must be finite")
    if not isinstance(max_lag, int) or not 1 <= max_lag < len(y) - 1:
        raise ValueError("max_lag is invalid")
    c = y - y.mean(); denom = float(c @ c)
    if denom == 0: raise ValueError("constant series")
    acf = [float(c[k:] @ c[:-k] / denom) for k in range(1, max_lag + 1)]
    q = len(y) * (len(y) + 2) * sum(a*a / (len(y)-k) for k, a in enumerate(acf, 1))
    return {"acf": acf, "ljung_box": float(q), "lag_limit": max_lag}
