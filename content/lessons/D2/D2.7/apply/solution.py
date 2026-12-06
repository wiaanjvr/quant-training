def poisson_rate_forecast(counts, exposures, future_exposures, exposure_units):
    """Forecast settlement-failure counts with exposures."""
    import math
    if not counts or len(counts) != len(exposures) or not future_exposures:
        raise ValueError("training and exposure vectors are required")
    y = [float(value) for value in counts]
    e = [float(value) for value in exposures]
    future = [float(value) for value in future_exposures]
    if any(value < 0 or not value.is_integer() for value in y) or any(value <= 0 or not math.isfinite(value) for value in e + future):
        raise ValueError("counts must be non-negative integers and exposures positive")
    rate = sum(y) / sum(e)
    expected = [rate * exposure for exposure in future]
    fitted = [rate * exposure for exposure in e]
    deviance = 2 * sum((value * math.log(value / mean) if value else 0.0) - (value - mean) for value, mean in zip(y, fitted))
    return {"rate": rate, "expected": expected, "deviance": deviance, "exposure_units": str(exposure_units)}
