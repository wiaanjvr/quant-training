def evaluate_sparse_selection_stability(folds, baseline_loss, minimum_frequency, maximum_selected_sets, minimum_improvement):
    """Judge a shortlist across time folds."""
    if not folds or not 0 < minimum_frequency <= 1 or maximum_selected_sets < 1:
        raise ValueError("fold and stability policy are invalid")
    counts = {}
    selected_sets = []
    losses = []
    for fold in folds:
        if set(fold) != {"coefficients", "validation_loss"} or not isinstance(fold["coefficients"], dict):
            raise ValueError("fold record is malformed")
        selected = sorted(name for name, value in fold["coefficients"].items() if float(value) != 0)
        selected_sets.append(tuple(selected))
        for name in selected:
            counts[name] = counts.get(name, 0) + 1
        losses.append(float(fold["validation_loss"]))
    frequencies = {name: count / len(folds) for name, count in counts.items()}
    stable = sorted(name for name, frequency in frequencies.items() if frequency >= minimum_frequency)
    mean_loss = sum(losses) / len(losses)
    distinct_sets = len(set(selected_sets))
    decision = "review_candidate" if stable and baseline_loss - mean_loss >= minimum_improvement and distinct_sets <= maximum_selected_sets else "baseline"
    return {"coefficient_frequency": {name: frequencies[name] for name in sorted(frequencies)}, "stable_features": stable, "mean_validation_loss": mean_loss, "distinct_selected_sets": distinct_sets, "folds": len(folds), "decision": decision}
