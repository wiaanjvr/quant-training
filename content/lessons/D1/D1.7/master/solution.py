def nested_feature_selection_review(outer_folds, minimum_frequency, minimum_improvement):
    """Audit the selected feature set, not only its score."""
    if not outer_folds or not 0 < minimum_frequency <= 1:
        raise ValueError("outer folds and frequency threshold are invalid")
    selected_by_fold = []
    counts = {}
    improvements = []
    leaky = 0
    for fold in outer_folds:
        if set(fold) != {"selected", "inner_scores", "outer_score", "baseline_outer", "selection_scope"}:
            raise ValueError("outer-fold selection record is malformed")
        selected = fold["selected"]
        if not isinstance(selected, list) or not selected or len(set(selected)) != len(selected) or not fold["inner_scores"]:
            raise ValueError("selected features and inner scores must be non-empty and unique")
        if fold["selection_scope"] not in {"outer_train", "all_data"}:
            raise ValueError("selection_scope must be outer_train or all_data")
        leaky += fold["selection_scope"] == "all_data"
        selected_by_fold.append(selected)
        for feature in selected:
            counts[feature] = counts.get(feature, 0) + 1
        improvements.append(float(fold["outer_score"]) - float(fold["baseline_outer"]))
    frequencies = {feature: count / len(outer_folds) for feature, count in counts.items()}
    stable = sorted(feature for feature, frequency in frequencies.items() if frequency >= minimum_frequency)
    mean_improvement = sum(improvements) / len(improvements)
    decision = "research_candidate" if leaky == 0 and mean_improvement > minimum_improvement and stable else "baseline"
    return {"selected_by_fold": selected_by_fold, "selection_frequency": {name: frequencies[name] for name in sorted(frequencies)}, "stable_features": stable, "outer_improvement": improvements, "mean_improvement": mean_improvement, "leaky_fold_count": leaky, "decision": decision}
