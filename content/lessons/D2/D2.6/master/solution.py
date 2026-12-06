def choose_dividend_alert_threshold(labels, probabilities, thresholds, review_capacity, maximum_calibration_gap):
    """Choose a cost-aware threshold and calibrate the warning list."""
    import math
    if not labels or len(labels) != len(probabilities) or not thresholds or review_capacity < 0 or maximum_calibration_gap < 0:
        raise ValueError("threshold evaluation inputs are invalid")
    y = [int(value) for value in labels]
    p = [float(value) for value in probabilities]
    if any(value not in (0, 1) for value in y) or any(not math.isfinite(value) or not 0 <= value <= 1 for value in p):
        raise ValueError("binary labels and valid probabilities are required")
    metrics = []
    for threshold in thresholds:
        threshold = float(threshold)
        if not 0 <= threshold <= 1:
            raise ValueError("thresholds must lie in [0, 1]")
        predicted = [int(value >= threshold) for value in p]
        tp = sum(actual == 1 and pred == 1 for actual, pred in zip(y, predicted))
        alerts = sum(predicted)
        positives = sum(y)
        precision = tp / alerts if alerts else 0.0
        recall = tp / positives if positives else 0.0
        f2_den = 4 * precision + recall
        f2 = 5 * precision * recall / f2_den if f2_den else 0.0
        metrics.append({"threshold": threshold, "alerts": alerts, "precision": precision, "recall": recall, "f2": f2})
    eligible = [record for record in metrics if record["alerts"] <= review_capacity]
    if not eligible:
        return {"threshold": None, "alerts": 0, "precision": 0.0, "recall": 0.0, "f2": 0.0, "brier": sum((prob - actual) ** 2 for actual, prob in zip(y, p)) / len(y), "candidate_metrics": metrics, "decision": "analyst_rule"}
    chosen = max(eligible, key=lambda record: (record["f2"], record["precision"], record["threshold"]))
    mean_probability = sum(p) / len(p)
    event_rate = sum(y) / len(y)
    calibration_gap = abs(mean_probability - event_rate)
    return {"threshold": chosen["threshold"], "alerts": chosen["alerts"], "precision": chosen["precision"], "recall": chosen["recall"], "f2": chosen["f2"], "brier": sum((prob - actual) ** 2 for actual, prob in zip(y, p)) / len(y), "candidate_metrics": metrics, "decision": "adviser_review" if chosen["f2"] > 0 and calibration_gap <= maximum_calibration_gap else "analyst_rule"}
