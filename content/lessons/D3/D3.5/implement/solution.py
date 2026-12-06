def boosted_update(current, weak_prediction, learning_rate):
    """Apply one shrunk gradient step."""
    import math
    values = [float(value) for value in (current, weak_prediction, learning_rate)]
    if not all(math.isfinite(value) for value in values) or not 0 < values[2] <= 1:
        raise ValueError("values must be finite and learning rate in (0, 1]")
    return values[0] + values[2] * values[1]
