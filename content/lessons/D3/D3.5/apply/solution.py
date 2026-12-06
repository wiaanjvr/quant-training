def one_dimensional_boosting_rounds(targets, group_assignments, learning_rate, rounds):
    """Fit sequential mean-residual weak learners."""
    import math
    y = [float(value) for value in targets]
    groups = [int(value) for value in group_assignments]
    if len(y) != len(groups) or not y or not 0 < learning_rate <= 1 or not isinstance(rounds, int) or rounds < 1:
        raise ValueError("boosting sample and controls are invalid")
    prediction = [sum(y) / len(y)] * len(y)
    history = []
    for round_number in range(1, rounds + 1):
        residual = [actual - current for actual, current in zip(y, prediction)]
        group_ids = sorted(set(groups))
        leaf_means = {group: sum(value for value, assigned in zip(residual, groups) if assigned == group) / sum(assigned == group for assigned in groups) for group in group_ids}
        prediction = [current + float(learning_rate) * leaf_means[group] for current, group in zip(prediction, groups)]
        history.append({"round": round_number, "predictions": list(prediction), "mse": sum((actual - current) ** 2 for actual, current in zip(y, prediction)) / len(y)})
    return history
