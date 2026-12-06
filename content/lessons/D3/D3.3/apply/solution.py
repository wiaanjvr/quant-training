def best_single_tree_split(features, labels):
    """Choose the best numeric threshold."""
    import math
    if len(features) != len(labels) or len(features) < 2:
        raise ValueError("features and labels must align with at least two rows")
    values = [float(value) for value in features]
    targets = [int(value) for value in labels]
    if any(not math.isfinite(value) for value in values) or any(value not in (0, 1) for value in targets):
        raise ValueError("features must be finite and labels binary")
    distinct = sorted(set(values))
    if len(distinct) < 2:
        raise ValueError("a split needs two distinct feature values")
    candidates = []
    for lower, upper in zip(distinct, distinct[1:]):
        threshold = (lower + upper) / 2
        left = [label for value, label in zip(values, targets) if value <= threshold]
        right = [label for value, label in zip(values, targets) if value > threshold]
        def gini(items):
            return 1.0 - sum((items.count(label) / len(items)) ** 2 for label in set(items))
        parent = targets
        gain = gini(parent) - len(left) / len(parent) * gini(left) - len(right) / len(parent) * gini(right)
        candidates.append((gain, threshold, left, right))
    gain, threshold, left, right = sorted(candidates, key=lambda item: (-item[0], item[1]))[0]
    return {"threshold": threshold, "gain": gain, "left": left, "right": right, "left_positive_rate": sum(left) / len(left), "right_positive_rate": sum(right) / len(right)}
