def review_r_d_ml_permutation_importance(baseline, permuted):
    """Recall Permutation importance with a direct private-wealth example."""
    if not permuted: raise ValueError("permutations")
    return sum(map(float,permuted))/len(permuted)-float(baseline)
