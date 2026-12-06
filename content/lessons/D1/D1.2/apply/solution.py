def validate_chronological_holdout(training, testing):
    """Keep preprocessing out of the test period."""
    import math
    if not training or not testing:
        raise ValueError("training and testing must be non-empty")
    required = {"as_of", "actual", "predicted", "baseline"}
    if any(not isinstance(row, dict) or set(row) != required for row in training + testing):
        raise ValueError("every record must contain the four scoring fields")
    train_dates = [row["as_of"] for row in training]
    test_dates = [row["as_of"] for row in testing]
    if len(set(train_dates + test_dates)) != len(train_dates) + len(test_dates):
        raise ValueError("as_of dates must be unique")
    if min(test_dates) <= max(train_dates):
        raise ValueError("test dates must follow training dates")
    errors = [float(row["actual"]) - float(row["predicted"]) for row in testing]
    baseline_errors = [float(row["actual"]) - float(row["baseline"]) for row in testing]
    rmse = math.sqrt(sum(value * value for value in errors) / len(errors))
    baseline_rmse = math.sqrt(sum(value * value for value in baseline_errors) / len(baseline_errors))
    return {"train_end": max(train_dates), "test_start": min(test_dates), "n_train": len(training), "n_test": len(testing), "rmse": rmse, "baseline_rmse": baseline_rmse, "improvement": baseline_rmse - rmse}
