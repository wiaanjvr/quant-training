def tune_svm_boundary(candidates, baseline_score, complexity_limit, maximum_calibration_gap, tolerance):
    """Choose C and gamma without overclaiming certainty."""
    if not candidates or complexity_limit < 1 or maximum_calibration_gap < 0 or tolerance < 0:
        raise ValueError("SVM selection policy is invalid")
    evaluated = []
    for candidate in candidates:
        if set(candidate) != {"c", "gamma", "validation_scores", "support_vector_count", "calibration_gap"} or not candidate["validation_scores"]:
            raise ValueError("candidate record is malformed")
        scores = [float(value) for value in candidate["validation_scores"]]
        mean = sum(scores) / len(scores)
        eligible = int(candidate["support_vector_count"]) <= complexity_limit and float(candidate["calibration_gap"]) <= maximum_calibration_gap
        evaluated.append({"c": float(candidate["c"]), "gamma": float(candidate["gamma"]), "mean_score": mean, "support_vector_count": int(candidate["support_vector_count"]), "calibration_gap": float(candidate["calibration_gap"]), "eligible": eligible})
    eligible_records = [record for record in evaluated if record["eligible"]]
    if not eligible_records:
        return {"path": evaluated, "selected": None, "decision": "baseline"}
    best = max(record["mean_score"] for record in eligible_records)
    selected = min((record for record in eligible_records if record["mean_score"] >= best - tolerance), key=lambda record: (record["support_vector_count"], record["gamma"], record["c"]))
    decision = "research_candidate" if selected["mean_score"] > baseline_score else "baseline"
    return {"path": evaluated, "selected": selected, "decision": decision}
