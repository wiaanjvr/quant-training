import numpy as np

def sample_acf(values, lags):
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or len(y) < 3 or not np.isfinite(y).all() or not lags:
        raise ValueError("need a finite series and positive lags")
    centred = y - y.mean(); denominator = float(np.dot(centred, centred))
    if denominator <= 0: raise ValueError("a constant series has no ACF")
    answer = []
    for lag in lags:
        if not isinstance(lag, int) or not 1 <= lag < len(y): raise ValueError("invalid lag")
        answer.append({"lag": lag, "acf": float(np.dot(centred[lag:], centred[:-lag]) / denominator)})
    return answer
