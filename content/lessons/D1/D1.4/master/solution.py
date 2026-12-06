def leakage_audit_report(folds, baseline_accuracy):
    """Rebuild the vendor evidence boundary."""
    import math
    if not isinstance(folds, list) or not folds or not 0 <= baseline_accuracy <= 1:
        raise ValueError("folds and baseline accuracy are invalid")
    leaked = []
    drops = []
    clean_scores = []
    preprocessing_leak = False
    temporal_leak = False
    for fold in folds:
        if not isinstance(fold, dict) or set(fold) != {"decision_date", "features", "preprocessing_scope", "reported_accuracy", "clean_accuracy"}:
            raise ValueError("fold audit record is malformed")
        if fold["preprocessing_scope"] not in {"train_only", "all_rows"}:
            raise ValueError("invalid preprocessing_scope")
        if fold["preprocessing_scope"] == "all_rows":
            preprocessing_leak = True
        for feature in fold["features"]:
            if set(feature) != {"name", "available_on", "source_type"}:
                raise ValueError("feature record is malformed")
            bad_type = feature["source_type"] in {"post_event", "target", "restated_history"}
            late = str(feature["available_on"]) > str(fold["decision_date"])
            if late or bad_type:
                temporal_leak = temporal_leak or late
                leaked.append(feature["name"])
        reported = float(fold["reported_accuracy"])
        clean = float(fold["clean_accuracy"])
        if not 0 <= reported <= 1 or not 0 <= clean <= 1:
            raise ValueError("accuracy must lie between zero and one")
        drops.append(reported - clean)
        clean_scores.append(clean)
    mean_drop = sum(drops) / len(drops)
    deployment = "reject" if leaked or preprocessing_leak or sum(clean_scores) / len(clean_scores) < baseline_accuracy else "research_only"
    return {"folds": len(folds), "leaked_features": sorted(set(leaked)), "accuracy_drop_by_fold": drops, "mean_accuracy_drop": mean_drop, "any_temporal_leak": temporal_leak, "any_preprocessing_leak": preprocessing_leak, "deployment": deployment}
