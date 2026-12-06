def evaluate_generalisation_proposal(folds, minimum_improvement):
    """Design the final margin-model evaluation."""
    import math
    if not isinstance(folds, list) or not folds or not isinstance(minimum_improvement, (int, float)):
        raise ValueError("folds must be non-empty and minimum_improvement numeric")
    rmses = []
    baseline_rmses = []
    valid = True
    for fold in folds:
        required = {"train_end", "test_start", "actual", "candidate", "baseline"}
        if not isinstance(fold, dict) or set(fold) != required:
            raise ValueError("each fold must contain the full evidence record")
        if fold["test_start"] <= fold["train_end"]:
            valid = False
        if not fold["actual"] or not (len(fold["actual"]) == len(fold["candidate"]) == len(fold["baseline"])):
            raise ValueError("fold vectors must align and be non-empty")
        actual = [float(value) for value in fold["actual"]]
        candidate = [float(value) for value in fold["candidate"]]
        baseline = [float(value) for value in fold["baseline"]]
        if not all(math.isfinite(value) for value in actual + candidate + baseline):
            raise ValueError("scores must be finite")
        rmses.append(math.sqrt(sum((a - p) ** 2 for a, p in zip(actual, candidate)) / len(actual)))
        baseline_rmses.append(math.sqrt(sum((a - p) ** 2 for a, p in zip(actual, baseline)) / len(actual)))
    improvements = [baseline - candidate for candidate, baseline in zip(rmses, baseline_rmses)]
    mean_rmse = sum(rmses) / len(rmses)
    mean_baseline = sum(baseline_rmses) / len(baseline_rmses)
    mean_improvement = sum(improvements) / len(improvements)
    return {"folds": len(folds), "mean_rmse": mean_rmse, "mean_baseline_rmse": mean_baseline, "mean_improvement": mean_improvement, "rmse_by_fold": rmses, "chronology_valid": valid, "decision": "research_candidate" if valid and mean_improvement >= minimum_improvement else "baseline"}
