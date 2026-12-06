def rare_message_review(labels, probabilities, thresholds, review_capacity, minimum_recall, minimum_precision):
    """Calibrate a rare-event alert queue."""
    if not labels or len(labels) != len(probabilities) or not thresholds or review_capacity < 0 or not 0 <= minimum_recall <= 1 or not 0 <= minimum_precision <= 1:
        raise ValueError("alert review inputs are invalid")
    y = [int(value) for value in labels]
    p = [float(value) for value in probabilities]
    if any(value not in (0, 1) for value in y) or any(not 0 <= value <= 1 for value in p):
        raise ValueError("binary labels and probabilities are required")
    candidates = []
    for threshold in thresholds:
        predicted = [int(value >= threshold) for value in p]
        alerts = sum(predicted)
        tp = sum(actual == 1 and pred == 1 for actual, pred in zip(y, predicted))
        recall = tp / sum(y) if sum(y) else 0.0
        precision = tp / alerts if alerts else 0.0
        candidates.append({"threshold": threshold, "alerts": alerts, "recall": recall, "precision": precision})
    eligible = [record for record in candidates if record["alerts"] <= review_capacity]
    if not eligible:
        chosen = {"threshold": None, "alerts": 0, "recall": 0.0, "precision": 0.0}
    else:
        chosen = max(eligible, key=lambda record: (record["recall"], record["precision"], record["threshold"]))
    all_routine_accuracy = 1.0 - sum(y) / len(y)
    calibration_gap = abs(sum(p) / len(p) - sum(y) / len(y))
    decision = "calibrated_alert" if chosen["recall"] > minimum_recall and chosen["precision"] > minimum_precision else "analyst_rule"
    return {"selected": chosen, "candidate_metrics": candidates, "all_routine_accuracy": all_routine_accuracy, "calibration_gap": calibration_gap, "decision": decision}
