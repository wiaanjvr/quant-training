def impute_inside_training_fold(training_values, validation_values):
    """Fit the imputer without test contamination."""
    import math
    if not isinstance(training_values, list) or not isinstance(validation_values, list) or not training_values:
        raise ValueError("training and validation values must be lists and training cannot be empty")
    clean = []
    for value in training_values:
        if value is not None:
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("training values must be finite or None")
            clean.append(number)
    if not clean:
        raise ValueError("training needs at least one observed value")
    ordered = sorted(clean)
    middle = len(ordered) // 2
    median = ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    def transform(values):
        output = []
        for value in values:
            if value is None:
                output.append(median)
            else:
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError("values must be finite or None")
                output.append(number)
        return output
    return {"median": median, "imputed_training": transform(training_values), "imputed_validation": transform(validation_values)}
