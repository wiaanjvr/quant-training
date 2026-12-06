def select_polynomial_complexity(x, y, candidates, tolerance, query_x):
    """Choose a curve with held-out evidence and a prediction boundary."""
    import numpy as np
    x_values = np.asarray(x, dtype=float)
    y_values = np.asarray(y, dtype=float)
    if len(x_values) != len(y_values) or len(x_values) < 2 or not candidates or tolerance < 0:
        raise ValueError("sample and candidate structure are invalid")
    centred = x_values - x_values.mean()
    scale = float(np.max(np.abs(centred)))
    if scale == 0 or not np.isfinite(x_values).all() or not np.isfinite(y_values).all():
        raise ValueError("x must vary and all values be finite")
    ranked = []
    for candidate in candidates:
        if set(candidate) != {"degree", "validation_losses"} or not isinstance(candidate["degree"], int) or candidate["degree"] >= len(x_values) or not candidate["validation_losses"]:
            raise ValueError("candidate is malformed")
        losses = [float(value) for value in candidate["validation_losses"]]
        ranked.append((sum(losses) / len(losses), candidate["degree"]))
    best = min(score for score, degree in ranked)
    degree = min(degree for score, degree in ranked if score <= best + tolerance)
    mean_score = next(score for score, candidate_degree in ranked if candidate_degree == degree)
    scaled = centred / scale
    matrix = np.vander(scaled, N=degree + 1, increasing=True)
    coefficients = np.linalg.lstsq(matrix, y_values, rcond=None)[0]
    predictions = []
    for value in query_x:
        value = float(value)
        query_scaled = (value - x_values.mean()) / scale
        prediction = float(np.dot(np.vander(np.asarray([query_scaled]), N=degree + 1, increasing=True)[0], coefficients))
        predictions.append({"x": value, "prediction": round(prediction, 12), "extrapolating": bool(value < x_values.min() or value > x_values.max())})
    return {"degree": degree, "coefficients": [round(float(value), 12) for value in coefficients], "mean_validation_loss": mean_score, "comparison_count": len(candidates), "support": [float(x_values.min()), float(x_values.max())], "predictions": predictions}
