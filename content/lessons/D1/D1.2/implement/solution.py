def holdout_regression_metrics(actual, predicted, baseline):
    """Score one untouched margin holdout."""
    import math
    if not actual or not (len(actual) == len(predicted) == len(baseline)):
        raise ValueError("vectors must align and be non-empty")
    values = [float(value) for value in actual + predicted + baseline]
    if not all(math.isfinite(value) for value in values):
        raise ValueError("predictions must be finite")
    errors = [float(a) - float(p) for a, p in zip(actual, predicted)]
    baseline_errors = [float(a) - float(p) for a, p in zip(actual, baseline)]
    rmse = math.sqrt(sum(error * error for error in errors) / len(errors))
    baseline_rmse = math.sqrt(sum(error * error for error in baseline_errors) / len(baseline_errors))
    mae = sum(abs(error) for error in errors) / len(errors)
    return {"rmse": rmse, "mae": mae, "baseline_rmse": baseline_rmse, "improvement": baseline_rmse - rmse}
