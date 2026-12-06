def dividend_cut_metrics(labels, probabilities, threshold=0.5):
    """Evaluate a rare dividend-cut classifier."""
    import math
    if not labels or len(labels) != len(probabilities) or not 0 <= threshold <= 1:
        raise ValueError("labels, probabilities and threshold are invalid")
    y = [int(value) for value in labels]
    p = [float(value) for value in probabilities]
    if any(value not in (0, 1) for value in y) or any(not math.isfinite(value) or not 0 <= value <= 1 for value in p):
        raise ValueError("labels must be binary and probabilities valid")
    predicted = [int(value >= threshold) for value in p]
    true_positive = sum(actual == 1 and pred == 1 for actual, pred in zip(y, predicted))
    false_positive = sum(actual == 0 and pred == 1 for actual, pred in zip(y, predicted))
    false_negative = sum(actual == 1 and pred == 0 for actual, pred in zip(y, predicted))
    alerts = sum(predicted)
    precision = true_positive / alerts if alerts else 0.0
    recall = true_positive / sum(y) if sum(y) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"alerts": alerts, "precision": precision, "recall": recall, "f1": f1, "accuracy": sum(actual == pred for actual, pred in zip(y, predicted)) / len(y), "brier": sum((prob - actual) ** 2 for actual, prob in zip(y, p)) / len(y), "mean_probability": sum(p) / len(p)}
