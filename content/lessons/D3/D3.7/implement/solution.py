def rbf_similarity(left, right, gamma, w_norm):
    """Calculate an RBF kernel and a hard margin."""
    import math
    left = [float(value) for value in left]
    right = [float(value) for value in right]
    gamma = float(gamma)
    norm = float(w_norm)
    if not left or len(left) != len(right) or gamma <= 0 or norm <= 0 or not all(math.isfinite(value) for value in left + right + [gamma, norm]):
        raise ValueError("vectors, gamma and normal-vector norm must be valid")
    return {"rbf_similarity": math.exp(-gamma * sum((first - second) ** 2 for first, second in zip(left, right))), "margin": 2.0 / norm}
