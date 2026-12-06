def forest_reliability_review(forest_probabilities, single_tree_probabilities, labels, oob_errors, permutation_losses, minimum_brier_gain, maximum_calibration_gap):
    """Compare forest and tree reliability over later quarters."""
    import math
    n = len(labels)
    if not n or len(forest_probabilities) != n or len(single_tree_probabilities) != n or not oob_errors:
        raise ValueError("prediction and label vectors must align")
    y = [int(value) for value in labels]
    forest = [float(value) for value in forest_probabilities]
    single = [float(value) for value in single_tree_probabilities]
    if any(value not in (0, 1) for value in y) or any(not 0 <= value <= 1 for value in forest + single):
        raise ValueError("labels and probabilities are invalid")
    forest_brier = sum((prob - actual) ** 2 for prob, actual in zip(forest, y)) / n
    single_brier = sum((prob - actual) ** 2 for prob, actual in zip(single, y)) / n
    oob_mean = sum(float(value) for value in oob_errors) / len(oob_errors)
    importance = []
    for record in permutation_losses:
        if set(record) != {"feature", "baseline_loss", "permuted_loss"}:
            raise ValueError("permutation record is malformed")
        importance.append({"feature": record["feature"], "importance": float(record["permuted_loss"]) - float(record["baseline_loss"])})
    calibration_gap = abs(sum(forest) / n - sum(y) / n)
    improves = single_brier - forest_brier >= minimum_brier_gain
    decision = "research_candidate" if improves and calibration_gap <= maximum_calibration_gap else "baseline"
    return {"metrics": {"forest_brier": forest_brier, "single_tree_brier": single_brier, "oob_mean_loss": oob_mean}, "importance": importance, "outperforms_single_tree": improves, "calibration_gap": calibration_gap, "decision": decision}
