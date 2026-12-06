def classify_learning_request(label_coverage, sequential_rewards):
    """Choose the learning paradigm."""
    if label_coverage not in {"all", "some", "none"}:
        raise ValueError("label_coverage must be all, some, or none")
    if not isinstance(sequential_rewards, bool):
        raise ValueError("sequential_rewards must be boolean")
    if sequential_rewards:
        return "reinforcement"
    return {"all": "supervised", "some": "semi-supervised", "none": "unsupervised"}[label_coverage]
