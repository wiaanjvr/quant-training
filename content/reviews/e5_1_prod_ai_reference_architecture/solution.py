def review_e5_1_prod_ai_reference_architecture(event, max_age_days=30):
    """Evaluate a compact typed event and expose its failure class."""
    required = {"item_id", "supported", "permitted", "status", "age_days"}
    if not isinstance(event, dict) or not required <= event.keys():
        raise ValueError("event must contain the complete contract")
    if not isinstance(event["item_id"], str) or not event["item_id"].strip():
        raise ValueError("item_id must be non-empty text")
    if not isinstance(event["supported"], bool) or not isinstance(event["permitted"], bool):
        raise ValueError("supported and permitted must be booleans")
    if event["status"] not in {"ok", "timeout", "conflict", "denied"}:
        raise ValueError("status is not recognised")
    if isinstance(event["age_days"], bool) or not isinstance(event["age_days"], int) or event["age_days"] < 0:
        raise ValueError("age_days must be a non-negative integer")
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    if event["status"] == "timeout":
        return {"decision": "retry", "reason": "timeout outcome is unknown", "requires_human": False}
    if event["status"] == "conflict":
        return {"decision": "conflict", "reason": "state conflicts and needs reconciliation", "requires_human": True}
    if event["status"] == "denied" or not event["permitted"]:
        return {"decision": "blocked", "reason": "permission or policy denied the request", "requires_human": True}
    if event["age_days"] > max_age_days:
        return {"decision": "abstain", "reason": "the evidence is stale", "requires_human": True}
    if not event["supported"]:
        return {"decision": "abstain", "reason": "the output lacks supporting evidence", "requires_human": True}
    return {"decision": "accept", "reason": "the supplied controls pass", "requires_human": False}
