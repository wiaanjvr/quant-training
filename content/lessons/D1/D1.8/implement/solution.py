def select_inner_hyperparameters(trials):
    """Select a setting from inner-fold scores."""
    if not isinstance(trials, list) or not trials:
        raise ValueError("trials must be a non-empty list")
    ranked = []
    for trial in trials:
        if not isinstance(trial, dict) or set(trial) != {"params", "scores"} or not trial["scores"] or not isinstance(trial["params"], dict):
            raise ValueError("trial records need params and scores")
        scores = [float(value) for value in trial["scores"]]
        ranked.append((sum(scores) / len(scores), str(trial["params"]), trial["params"]))
    mean, _, params = sorted(ranked, key=lambda item: (-item[0], item[1]))[0]
    return {"mean_score": mean, "params": params}
