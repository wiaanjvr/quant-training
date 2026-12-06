def frame_department_request(request):
    """Frame one department request."""
    required = {"id", "label_coverage", "sequential_rewards", "target", "baseline", "decision", "prohibited_use"}
    if not isinstance(request, dict) or set(request) != required:
        raise ValueError("request must contain exactly the required framing fields")
    if request["label_coverage"] not in {"all", "some", "none"} or not isinstance(request["sequential_rewards"], bool):
        raise ValueError("invalid paradigm evidence")
    if not all(isinstance(request[key], str) and request[key].strip() for key in ("id", "baseline", "decision", "prohibited_use")):
        raise ValueError("id, baseline, decision and prohibited_use must be non-empty text")
    paradigm = "reinforcement" if request["sequential_rewards"] else {"all": "supervised", "some": "semi-supervised", "none": "unsupervised"}[request["label_coverage"]]
    ready = bool(request["decision"].strip()) and (paradigm != "supervised" or bool(str(request["target"]).strip()))
    return {"id": request["id"], "paradigm": paradigm, "target": request["target"], "baseline": request["baseline"], "decision": request["decision"], "prohibited_use": request["prohibited_use"], "ready": ready}
