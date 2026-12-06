def select_knn_configuration(training, validation, candidate_ks, tolerance, review_query):
    """Choose K and report the analyst analogues."""
    import math
    if not training or not validation or not candidate_ks or tolerance < 0:
        raise ValueError("training, validation and K candidates are invalid")
    raw = [[float(value) for value in row[0]] for row in training]
    labels = [str(row[1]) for row in training]
    dimension = len(raw[0])
    if any(len(row) != dimension for row in raw):
        raise ValueError("training dimensions must align")
    columns = list(zip(*raw))
    means = [sum(column) / len(column) for column in columns]
    stds = [math.sqrt(sum((value - mean) ** 2 for value in column) / len(column)) for column, mean in zip(columns, means)]
    if any(std == 0 for std in stds):
        raise ValueError("features must vary")
    def scale(values):
        values = [float(value) for value in values]
        if len(values) != dimension:
            raise ValueError("query dimension is invalid")
        return [(value - mean) / std for value, mean, std in zip(values, means, stds)]
    scaled_train = [scale(row) for row in raw]
    def predict(query, k):
        q = scale(query)
        scores = [(sum((left - right) ** 2 for left, right in zip(q, row)), label) for row, label in zip(scaled_train, labels)]
        nearest = [label for _, label in sorted(scores, key=lambda item: (item[0], item[1]))[:k]]
        return min(set(nearest), key=lambda label: (-nearest.count(label), label)), nearest
    scores = []
    for k in candidate_ks:
        if not isinstance(k, int) or k % 2 == 0 or not 0 < k <= len(training):
            raise ValueError("candidate K must be odd and fit training")
        accuracy = sum(predict(query, k)[0] == str(label) for query, label in validation) / len(validation)
        scores.append({"k": k, "accuracy": accuracy})
    best = max(record["accuracy"] for record in scores)
    chosen = min(record["k"] for record in scores if record["accuracy"] >= best - tolerance)
    prediction, neighbours = predict(review_query, chosen)
    return {"scores": scores, "chosen_k": chosen, "review_prediction": prediction, "review_neighbours": neighbours, "decision": "research_candidate" if best > 0 else "baseline"}
