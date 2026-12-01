import numpy as np


def float32_is_safe(values, decimals):
    """True if every non-missing value survives float32 storage and rounding back to `decimals` places."""
    original = np.asarray(values, dtype=float)
    original = original[~np.isnan(original)]
    restored = np.round(original.astype(np.float32).astype(np.float64), decimals)
    return bool(np.array_equal(restored, original))
