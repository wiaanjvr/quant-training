def compare_boosting_fold_scores(library_scores, baseline, trial_counts, common_budget):
    """Compare libraries on paired folds."""
    import math
    if not isinstance(library_scores, dict) or not library_scores or not baseline or common_budget < 1:
        raise ValueError("library comparison inputs are invalid")
    result = {}
    for library, scores in library_scores.items():
        if len(scores) != len(baseline) or library not in trial_counts or not scores:
            raise ValueError("library folds and trial counts must align")
        gaps = [float(score) - float(base) for score, base in zip(scores, baseline)]
        mean = sum(gaps) / len(gaps)
        sd = math.sqrt(sum((gap - mean) ** 2 for gap in gaps) / (len(gaps) - 1)) if len(gaps) > 1 else 0.0
        result[library] = {"mean_gap": mean, "gap_sd": sd, "standard_error": sd / math.sqrt(len(gaps))}
    budget_fair = all(int(count) == common_budget for count in trial_counts.values()) and set(trial_counts) == set(library_scores)
    return {"libraries": result, "trial_counts": dict(trial_counts), "budget_fair": budget_fair}
