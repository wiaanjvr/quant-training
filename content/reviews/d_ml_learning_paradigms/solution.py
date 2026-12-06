def review_r_d_ml_learning_paradigms(coverage, sequential=False):
    """Recall Supervised, unsupervised, semi-supervised and reinforcement learning with a direct private-wealth example."""
    if coverage not in {"all","some","none"}: raise ValueError("coverage")
    if sequential: return "reinforcement"
    return {"all":"supervised","some":"semi-supervised","none":"unsupervised"}[coverage]
