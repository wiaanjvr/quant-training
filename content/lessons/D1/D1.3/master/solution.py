def produce_bias_variance_review(candidates, baseline_test_loss):
    """Select a model family from learning and validation evidence."""
    if not candidates or baseline_test_loss < 0:
        raise ValueError("candidates must be non-empty and baseline loss non-negative")
    reviewed = []
    for candidate in candidates:
        if not isinstance(candidate, dict) or set(candidate) != {"name", "complexity", "train_curve", "validation_curve", "test_loss"}:
            raise ValueError("candidate evidence record is malformed")
        train = [float(value) for value in candidate["train_curve"]]
        validation = [float(value) for value in candidate["validation_curve"]]
        if len(train) != len(validation) or len(train) < 2 or any(value < 0 for value in train + validation):
            raise ValueError("curves must align, have two points and contain non-negative losses")
        gap = validation[-1] - train[-1]
        if train[-1] > .15 and abs(gap) < .04:
            diagnosis = "underfitting"
        elif gap > .05 and train[-1] < train[0]:
            diagnosis = "overfitting"
        else:
            diagnosis = "balanced"
        reviewed.append({"name": candidate["name"], "complexity": candidate["complexity"], "final_train": train[-1], "final_validation": validation[-1], "gap": gap, "diagnosis": diagnosis, "test_loss": float(candidate["test_loss"])})
    eligible = [item for item in reviewed if item["diagnosis"] != "overfitting"]
    chosen = min(eligible, key=lambda item: (item["test_loss"], item["complexity"], item["name"])) if eligible else min(reviewed, key=lambda item: (item["test_loss"], item["complexity"]))
    decision = "research_candidate" if chosen["diagnosis"] != "overfitting" and chosen["test_loss"] < float(baseline_test_loss) else "baseline"
    return {"curves": reviewed, "selected": chosen["name"], "selected_test_loss": chosen["test_loss"], "decision": decision}
