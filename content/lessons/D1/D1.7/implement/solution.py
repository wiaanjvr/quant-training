def filter_correlated_features(correlations, k):
    """Apply a fold-local correlation filter."""
    import math
    if not isinstance(correlations, dict) or not correlations or not isinstance(k, int) or isinstance(k, bool) or not 0 < k <= len(correlations):
        raise ValueError("k must fit a non-empty correlation mapping")
    clean = []
    for name, value in correlations.items():
        number = float(value)
        if not isinstance(name, str) or not name or not math.isfinite(number):
            raise ValueError("feature names and correlations must be valid")
        clean.append((name, number))
    return [name for name, value in sorted(clean, key=lambda item: (-abs(item[1]), item[0]))[:k]]
