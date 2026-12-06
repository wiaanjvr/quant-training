def poisson_operations_review(counts, exposures, validation_counts, validation_exposures, baseline_rate):
    """Compare a rate model with last-week operations."""
    import math
    def validate_counts(values, units):
        y = [float(value) for value in values]
        e = [float(value) for value in units]
        if not y or len(y) != len(e) or any(value < 0 or not value.is_integer() for value in y) or any(value <= 0 for value in e):
            raise ValueError("counts and exposures are invalid")
        return y, e
    y, e = validate_counts(counts, exposures)
    validation_y, validation_e = validate_counts(validation_counts, validation_exposures)
    if baseline_rate <= 0:
        raise ValueError("baseline rate must be positive")
    rate = sum(y) / sum(e)
    fitted = [rate * exposure for exposure in validation_e]
    baseline = [float(baseline_rate) * exposure for exposure in validation_e]
    def deviance(actual, means):
        return 2 * sum((value * math.log(value / mean) if value else 0.0) - (value - mean) for value, mean in zip(actual, means))
    model_deviance = deviance(validation_y, fitted)
    baseline_deviance = deviance(validation_y, baseline)
    pearson = sum((actual - mean) ** 2 / mean for actual, mean in zip(validation_y, fitted))
    dispersion = pearson / max(1, len(validation_y) - 1)
    decision = "staffing_support" if model_deviance < baseline_deviance and .5 <= dispersion <= 2.0 else "baseline"
    return {"rate": rate, "expected_counts": fitted, "model_deviance": model_deviance, "baseline_deviance": baseline_deviance, "dispersion": dispersion, "decision": decision}
