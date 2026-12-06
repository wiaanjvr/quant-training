def frame_model_charter(requests, population, decision_date):
    """Write the four-request model charter."""
    if not isinstance(requests, list) or not requests:
        raise ValueError("requests must be a non-empty list")
    if not isinstance(population, str) or not population.strip() or not isinstance(decision_date, str) or not decision_date.strip():
        raise ValueError("population and decision_date must be non-empty text")
    required = {"id", "label_coverage", "sequential_rewards", "target_horizon_days", "target_event", "baseline", "decision", "forbidden_action"}
    framed = []
    for request in requests:
        if not isinstance(request, dict) or set(request) != required:
            raise ValueError("every request must contain the charter fields")
        if request["label_coverage"] not in {"all", "some", "none"} or not isinstance(request["sequential_rewards"], bool):
            raise ValueError("invalid paradigm evidence")
        horizon = request["target_horizon_days"]
        if horizon is not None and (isinstance(horizon, bool) or not isinstance(horizon, int) or horizon <= 0):
            raise ValueError("target_horizon_days must be positive or None")
        paradigm = "reinforcement" if request["sequential_rewards"] else {"all": "supervised", "some": "semi-supervised", "none": "unsupervised"}[request["label_coverage"]]
        target_ready = paradigm not in {"supervised", "semi-supervised"} or (bool(str(request["target_event"]).strip()) and horizon is not None)
        action_ready = paradigm != "reinforcement" or bool(str(request["decision"]).strip())
        framed.append({"id": request["id"], "paradigm": paradigm, "target_definition": request["target_event"] if horizon is None else f'{request["target_event"]} within {horizon} days', "baseline": request["baseline"], "permitted_use": request["decision"], "forbidden_action": request["forbidden_action"], "ready": bool(target_ready and action_ready)})
    return {"population": population, "decision_date": decision_date, "requests": framed}
