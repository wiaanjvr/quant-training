def train_bernoulli_naive_bayes(feature_rows, labels, new_messages, smoothing, threshold):
    """Fit a smoothed Bernoulli message model."""
    import math
    if not feature_rows or len(feature_rows) != len(labels) or smoothing <= 0 or not 0 <= threshold <= 1:
        raise ValueError("training sample or smoothing settings are invalid")
    y = [int(value) for value in labels]
    if any(value not in (0, 1) for value in y) or not new_messages:
        raise ValueError("binary labels and new messages are required")
    rows = [[int(value) for value in row] for row in feature_rows]
    width = len(rows[0])
    if width < 1 or any(len(row) != width or any(value not in (0, 1) for value in row) for row in rows):
        raise ValueError("feature rows must align and be binary")
    class_zero = [row for row, label in zip(rows, y) if label == 0]
    class_one = [row for row, label in zip(rows, y) if label == 1]
    if not class_zero or not class_one:
        raise ValueError("both classes are required")
    priors = {0: (len(class_zero) + smoothing) / (len(rows) + 2 * smoothing), 1: (len(class_one) + smoothing) / (len(rows) + 2 * smoothing)}
    likelihoods = {}
    for label, subset in ((0, class_zero), (1, class_one)):
        likelihoods[label] = [(sum(row[column] for row in subset) + smoothing) / (len(subset) + 2 * smoothing) for column in range(width)]
    probabilities = []
    predictions = []
    for message in new_messages:
        if len(message) != width:
            raise ValueError("new message dimension is invalid")
        log_scores = {}
        for label in (0, 1):
            score = math.log(priors[label])
            for index, observed in enumerate(message):
                rate = likelihoods[label][index]
                score += math.log(rate if int(observed) == 1 else 1 - rate)
            log_scores[label] = score
        best = max(log_scores.values())
        exp_scores = {label: math.exp(log_scores[label] - best) for label in (0, 1)}
        probability = exp_scores[1] / sum(exp_scores.values())
        probabilities.append(probability)
        predictions.append(int(probability >= threshold))
    return {"priors": priors, "likelihoods": likelihoods, "predictions": predictions, "probabilities": probabilities}
