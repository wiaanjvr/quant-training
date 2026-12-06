def kernel_svm_decision_score(support_vectors, query, bias, gamma):
    """Score a query from an SVM's support vectors."""
    import math
    if not support_vectors or gamma <= 0:
        raise ValueError("support vectors and gamma are required")
    query = [float(value) for value in query]
    score = float(bias)
    for row in support_vectors:
        if set(row) != {"features", "label", "alpha"} or int(row["label"]) not in (-1, 1):
            raise ValueError("support record is malformed")
        features = [float(value) for value in row["features"]]
        alpha = float(row["alpha"])
        if len(features) != len(query) or alpha < 0 or not math.isfinite(alpha):
            raise ValueError("support dimensions and alpha must be valid")
        score += alpha * int(row["label"]) * math.exp(-float(gamma) * sum((left - right) ** 2 for left, right in zip(query, features)))
    return {"score": score, "class": int(score >= 0)}
