def soft_threshold_coefficient(signal, x_square, penalty, l1_ratio=1.0):
    """Apply one L1 coordinate update."""
    import math
    signal, x_square, penalty, l1_ratio = map(float, (signal, x_square, penalty, l1_ratio))
    if not all(math.isfinite(value) for value in (signal, x_square, penalty, l1_ratio)) or x_square <= 0 or penalty < 0 or not 0 <= l1_ratio <= 1:
        raise ValueError("soft-threshold inputs are invalid")
    threshold = penalty * l1_ratio
    shrunk = 0.0 if abs(signal) <= threshold else math.copysign(abs(signal) - threshold, signal)
    return shrunk / (x_square + penalty * (1 - l1_ratio))
