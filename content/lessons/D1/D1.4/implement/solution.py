def audit_point_in_time_features(features, decision_date):
    """Audit feature availability dates."""
    if not isinstance(features, list) or not features:
        raise ValueError("features must be a non-empty list")
    leaked = []
    usable = []
    blocked_types = {"post_event", "target", "restated_history"}
    for feature in features:
        if not isinstance(feature, dict) or set(feature) != {"name", "available_on", "source_type"} or not feature["name"]:
            raise ValueError("each feature must have name, available_on and source_type")
        if str(feature["available_on"]) > str(decision_date) or feature["source_type"] in blocked_types:
            leaked.append(feature["name"])
        else:
            usable.append(feature["name"])
    return {"leaked": leaked, "usable": usable}
