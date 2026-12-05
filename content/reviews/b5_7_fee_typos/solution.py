import numpy as np


def huber_fee(fees, k=1.345):
    """Huber M-estimate of location, scale fixed at the MAD, by iteratively reweighted least squares."""
    x = np.asarray(fees, dtype=float)
    scale = 1.4826 * np.median(np.abs(x - np.median(x)))
    mu = np.median(x)
    if scale == 0:
        return float(mu)
    for _ in range(1000):
        weights = np.minimum(1.0, k * scale / np.maximum(np.abs(x - mu), 1e-300))
        new = np.sum(weights * x) / np.sum(weights)
        if abs(new - mu) < 1e-12 * scale:
            return float(new)
        mu = new
    return float(mu)


fees = [12.40, 11.95, 13.10, 12.75, 1240.00, 12.20, 11.80, 12.95, 13.40, 12.10,
        12.60, 125.50, 12.85, 12.30, 11.70, 13.05, 12.45, 12.90, 12.15, 12.55]
print(f"mean GBP {np.mean(fees):.3f}, median GBP {np.median(fees):.3f}, Huber GBP {huber_fee(fees):.3f}")
