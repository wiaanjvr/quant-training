def interpret_model_evidence(feature_records):
    """Produce an interpretation audit for the investment committee."""
    import math
    if not isinstance(feature_records, list) or not feature_records:
        raise ValueError("feature records must be a non-empty list")
    features = []
    for feature in feature_records:
        if set(feature) != {"name", "baseline_loss", "permuted_losses", "correlated_with", "pdp_range", "observed_min", "observed_max"} or not feature["permuted_losses"]:
            raise ValueError("feature interpretation record is malformed")
        baseline = float(feature["baseline_loss"])
        losses = [float(value) for value in feature["permuted_losses"]]
        if not all(math.isfinite(value) and value >= 0 for value in [baseline] + losses):
            raise ValueError("losses must be finite and non-negative")
        importance = sum(losses) / len(losses) - baseline
        outside = float(feature["pdp_range"][0]) < float(feature["observed_min"]) or float(feature["pdp_range"][1]) > float(feature["observed_max"])
        features.append({"name": feature["name"], "importance": importance, "correlated_with": list(feature["correlated_with"]), "out_of_support": outside})
    strongest = max(features, key=lambda item: (item["importance"], item["name"]))
    unstable = [item["name"] for item in features if item["correlated_with"]]
    outside_names = [item["name"] for item in features if item["out_of_support"]]
    classification = "reviewable" if strongest["importance"] > 0 and not outside_names else "qualified"
    return {"features": features, "most_reliant": strongest["name"], "unstable_correlations": unstable, "out_of_support_features": outside_names, "interpretation": classification}
