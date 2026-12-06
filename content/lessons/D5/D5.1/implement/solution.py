import numpy as np

def decompose_series(values, period):
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or len(y) < 2 * period or not np.isfinite(y).all():
        raise ValueError("need a finite one-dimensional series and at least two seasons")
    if not isinstance(period, int) or period < 2:
        raise ValueError("period must be an integer of at least two")
    trend = np.convolve(y, np.ones(period) / period, mode="same")
    detrended = y - trend
    seasonal = np.array([np.mean(detrended[i::period]) for i in range(period)])
    seasonal -= seasonal.mean()
    fitted = np.resize(seasonal, len(y))
    residual = y - trend - fitted
    return {"trend": trend.tolist(), "seasonal": fitted.tolist(),
            "residual": residual.tolist()}
