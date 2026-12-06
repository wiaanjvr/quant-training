def standardised_knn_prediction(query, training, k):
    """Fit KNN scaling on train and predict a new issuer."""
    import math
    if not training or len(training) < k or k < 1 or not isinstance(k, int):
        raise ValueError("K must fit the training sample")
    raw = [[float(value) for value in row[0]] for row in training]
    labels = [str(row[1]) for row in training]
    if not raw or len({len(row) for row in raw}) != 1 or len(raw[0]) != len(query):
        raise ValueError("feature dimensions must match")
    columns = list(zip(*raw))
    means = [sum(column) / len(column) for column in columns]
    stds = [math.sqrt(sum((value - mean) ** 2 for value in column) / len(column)) for column, mean in zip(columns, means)]
    if any(std == 0 for std in stds):
        raise ValueError("standardised KNN requires varying training features")
    def scale(values):
        values = [float(value) for value in values]
        return [(value - mean) / std for value, mean, std in zip(values, means, stds)]
    scaled_query = scale(query)
    scores = [(sum((left - right) ** 2 for left, right in zip(scaled_query, scale(row))), label) for row, label in zip(raw, labels)]
    nearest_labels = [label for _, label in sorted(scores, key=lambda item: (item[0], item[1]))[:k]]
    return {"means": means, "stds": stds, "nearest": nearest_labels, "prediction": min(set(nearest_labels), key=lambda label: (-nearest_labels.count(label), label))}
