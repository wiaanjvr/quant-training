def evaluate_nested_trials(outer_folds):
    """Estimate one tuned procedure in outer folds."""
    if not isinstance(outer_folds, list) or not outer_folds:
        raise ValueError("outer folds must be a non-empty list")
    reviewed = []
    for fold in outer_folds:
        if set(fold) != {"trials", "outer_score", "baseline"} or not fold["trials"]:
            raise ValueError("outer fold is malformed")
        ranked = []
        for trial in fold["trials"]:
            if set(trial) != {"params", "scores"} or not trial["scores"]:
                raise ValueError("trial is malformed")
            scores = [float(value) for value in trial["scores"]]
            ranked.append((sum(scores) / len(scores), str(trial["params"]), trial["params"]))
        inner, _, params = sorted(ranked, key=lambda item: (-item[0], item[1]))[0]
        reviewed.append({"params": params, "inner_mean": inner, "outer_score": float(fold["outer_score"]), "baseline": float(fold["baseline"]), "outer_improvement": float(fold["outer_score"]) - float(fold["baseline"])})
    return {"folds": reviewed, "mean_outer_improvement": sum(fold["outer_improvement"] for fold in reviewed) / len(reviewed)}
