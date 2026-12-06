def review_r_d_ml_tree_pruning(labels):
    """Recall Depth, pruning and the instability of single trees with a direct private-wealth example."""
    if not labels: raise ValueError("node")
    return 1-sum((labels.count(x)/len(labels))**2 for x in set(labels))
