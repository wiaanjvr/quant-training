def review_r_d_ml_interpretability_limits(baseline, permuted):
    """Recall What interpretability tools can and cannot tell you with a direct private-wealth example."""
    if not permuted: raise ValueError("permutations")
    return sum(map(float,permuted))/len(permuted)-float(baseline)
