def margin_regression_evaluation(x_train, y_train, x_test, y_test, minimum_improvement):
    """Compare an operating-margin line with a naive mean."""
    import numpy as np
    train_x = np.asarray(x_train, dtype=float)
    train_y = np.asarray(y_train, dtype=float)
    test_x = np.asarray(x_test, dtype=float)
    test_y = np.asarray(y_test, dtype=float)
    if train_x.ndim != 1 or test_x.ndim != 1 or len(train_x) != len(train_y) or len(test_x) != len(test_y) or len(train_x) < 2 or not len(test_x):
        raise ValueError("train and test vectors must align and be non-empty")
    if np.ptp(train_x) == 0 or not all(np.isfinite(array).all() for array in (train_x, train_y, test_x, test_y)):
        raise ValueError("training x must vary and all values be finite")
    matrix = np.column_stack([np.ones(len(train_x)), train_x])
    intercept, slope = np.linalg.lstsq(matrix, train_y, rcond=None)[0]
    predictions = intercept + slope * test_x
    baseline = np.full(len(test_y), train_y.mean())
    residual = test_y - predictions
    candidate_rmse = float(np.sqrt(np.mean(residual ** 2)))
    baseline_rmse = float(np.sqrt(np.mean((test_y - baseline) ** 2)))
    mae = float(np.mean(np.abs(residual)))
    r_squared = 1.0 - float(np.sum(residual ** 2) / np.sum((test_y - train_y.mean()) ** 2)) if np.ptp(test_y) != 0 else 0.0
    decision = "candidate" if baseline_rmse - candidate_rmse >= minimum_improvement else "baseline"
    return {"intercept": round(float(intercept), 12), "slope": round(float(slope), 12), "candidate_rmse": round(candidate_rmse, 12), "candidate_mae": round(mae, 12), "baseline_rmse": round(baseline_rmse, 12), "r_squared_test": round(r_squared, 12), "n_test": len(test_y), "prediction_range": [round(float(predictions.min()), 12), round(float(predictions.max()), 12)], "decision": decision}
