def poisson_deviance(counts, means):
    """Calculate Poisson deviance for count observations."""
    import math
    if not counts or len(counts) != len(means):
        raise ValueError("counts and means must align and be non-empty")
    y_values = [float(value) for value in counts]
    means = [float(value) for value in means]
    if any(value < 0 or not value.is_integer() or not math.isfinite(value) for value in y_values):
        raise ValueError("counts must be finite non-negative integers")
    if any(value <= 0 or not math.isfinite(value) for value in means):
        raise ValueError("means must be positive and finite")
    return 2 * sum((value * math.log(value / mean) if value else 0.0) - (value - mean) for value, mean in zip(y_values, means))
