def knn_classify(query, training, k):
    """Vote over the K nearest scaled examples."""
    if not training or not isinstance(k, int) or isinstance(k, bool) or not 0 < k <= len(training):
        raise ValueError("k must fit the training set")
    query_values = [float(value) for value in query]
    distances = []
    for row in training:
        if not isinstance(row, (list, tuple)) or len(row) != 2:
            raise ValueError("training rows need features and label")
        features, label = row
        feature_values = [float(value) for value in features]
        if len(feature_values) != len(query_values):
            raise ValueError("feature dimensions must match")
        distances.append((sum((left - right) ** 2 for left, right in zip(query_values, feature_values)), str(label)))
    nearest = sorted(distances, key=lambda item: (item[0], item[1]))[:k]
    labels = [label for _, label in nearest]
    return min(set(labels), key=lambda label: (-labels.count(label), label))
