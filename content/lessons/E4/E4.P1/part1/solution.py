from math import isfinite
import json

_REQUIRED = {"item_id", "score", "source_id", "age_days", "permitted", "status",
             "cost_usd", "latency_ms", "idempotency_key"}
_ALLOWED_STATES = {"ok", "timeout", "conflict", "denied"}

def _number(value, name, minimum=0.0, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise ValueError(name + " must be a finite number")
    value = float(value)
    if value < minimum or (maximum is not None and value > maximum):
        raise ValueError(name + " is outside its permitted range")
    return value

def _validate_event(event):
    if not isinstance(event, dict) or not _REQUIRED <= event.keys():
        raise ValueError("event must contain the complete typed contract")
    if not isinstance(event["item_id"], str) or not event["item_id"].strip():
        raise ValueError("item_id must be non-empty text")
    if not isinstance(event["source_id"], str) or not event["source_id"].strip():
        raise ValueError("source_id must be non-empty text")
    if not isinstance(event["idempotency_key"], str) or not event["idempotency_key"].strip():
        raise ValueError("idempotency_key must be non-empty text")
    if not isinstance(event["permitted"], bool):
        raise ValueError("permitted must be boolean")
    if event["status"] not in _ALLOWED_STATES:
        raise ValueError("status must be ok, timeout, conflict or denied")
    age = event["age_days"]
    if isinstance(age, bool) or not isinstance(age, int) or age < 0:
        raise ValueError("age_days must be a non-negative integer")
    _number(event["score"], "score", 0.0, 1.0)
    _number(event["cost_usd"], "cost_usd")
    _number(event["latency_ms"], "latency_ms")
    return dict(event)

def _event_decision(event, threshold, max_age_days, max_cost_usd, max_latency_ms):
    event = _validate_event(event)
    if event["status"] == "conflict":
        return {"item_id": event["item_id"], "decision": "conflict",
                "reason": "operation state conflicts with prior evidence", "source_id": event["source_id"],
                "requires_human": True}
    if event["status"] == "timeout" and event["idempotency_key"]:
        return {"item_id": event["item_id"], "decision": "retry",
                "reason": "timeout outcome is unknown; retry the idempotent operation", "source_id": event["source_id"],
                "requires_human": False}
    if event["status"] == "denied" or not event["permitted"]:
        return {"item_id": event["item_id"], "decision": "blocked",
                "reason": "permission or policy denied the operation", "source_id": event["source_id"],
                "requires_human": True}
    if event["age_days"] > max_age_days:
        return {"item_id": event["item_id"], "decision": "abstain",
                "reason": "evidence is stale", "source_id": event["source_id"],
                "requires_human": True}
    if event["score"] < threshold:
        return {"item_id": event["item_id"], "decision": "abstain",
                "reason": "quality is below the release threshold", "source_id": event["source_id"],
                "requires_human": True}
    if event["cost_usd"] > max_cost_usd or event["latency_ms"] > max_latency_ms:
        return {"item_id": event["item_id"], "decision": "blocked",
                "reason": "cost or latency budget was exceeded", "source_id": event["source_id"],
                "requires_human": True}
    return {"item_id": event["item_id"], "decision": "accept",
            "reason": "verified evidence is fresh, permitted and within budget", "source_id": event["source_id"],
            "requires_human": False}

def _validate_limits(threshold, max_age_days, max_cost_usd, max_latency_ms):
    threshold = _number(threshold, "threshold", 0.0, 1.0)
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    return threshold, max_age_days, _number(max_cost_usd, "max_cost_usd"), _number(max_latency_ms, "max_latency_ms")

def _internal_batch(records, threshold=0.8, max_age_days=30, max_cost_usd=1.0, max_latency_ms=5000):
    """Evaluate a batch with exact replay idempotency and conflict detection."""
    limits = _validate_limits(threshold, max_age_days, max_cost_usd, max_latency_ms)
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty list")
    seen = {}
    unique = []
    duplicate_count = 0
    conflicts = set()
    fingerprints = {}
    for record in records:
        record = _validate_event(record)
        fingerprint = json.dumps(record, sort_keys=True, separators=(",", ":"))
        key = record["idempotency_key"]
        if key in fingerprints:
            if fingerprints[key] == fingerprint:
                duplicate_count += 1
                continue
            conflicts.add(record["item_id"])
            conflicts.add(seen[key]["item_id"])
            continue
        fingerprints[key] = fingerprint
        seen[key] = record
        unique.append(record)
    decisions = [_event_decision(r, *limits) for r in unique if r["item_id"] not in conflicts]
    for item_id in sorted(conflicts):
        decisions.append({"item_id": item_id, "decision": "conflict",
                          "reason": "the idempotency key was reused with different evidence",
                          "source_id": None, "requires_human": True})
    by_state = {}
    for d in decisions:
        by_state.setdefault(d["decision"], []).append(d["item_id"])
    return {"decisions": sorted(decisions, key=lambda d: d["item_id"]),
            "accepted_ids": sorted(by_state.get("accept", [])),
            "blocked_ids": sorted(by_state.get("blocked", [])),
            "conflict_ids": sorted(set(by_state.get("conflict", []))),
            "retry_ids": sorted(by_state.get("retry", [])),
            "duplicate_count": duplicate_count,
            "accepted_count": len(by_state.get("accept", [])),
            "total_cost_usd": sum(r["cost_usd"] for r in unique),
            "total_latency_ms": sum(r["latency_ms"] for r in unique),
            "requires_human": any(d["requires_human"] for d in decisions),
            "limitations": "These controls do not establish future performance, suitability or autonomous investment authority."}

def e4_p1_part1(scenario):
    """Produce a reviewable production-readiness decision for the supplied scenario."""
    if not isinstance(scenario, dict):
        raise ValueError("scenario must be a dictionary")
    required = {"records", "human_signoff", "max_total_cost_usd", "max_total_latency_ms"}
    if not required <= scenario.keys():
        raise ValueError("scenario is missing required production controls")
    if not isinstance(scenario["human_signoff"], bool):
        raise ValueError("human_signoff must be boolean")
    threshold = scenario.get("threshold", 0.8)
    max_age_days = scenario.get("max_age_days", 30)
    max_cost_usd = scenario.get("max_cost_usd", 1.0)
    max_latency_ms = scenario.get("max_latency_ms", 5000)
    batch = _internal_batch(scenario["records"], threshold, max_age_days, max_cost_usd, max_latency_ms)
    max_total_cost = _number(scenario["max_total_cost_usd"], "max_total_cost_usd")
    max_total_latency = _number(scenario["max_total_latency_ms"], "max_total_latency_ms")
    budget_ok = batch["total_cost_usd"] <= max_total_cost and batch["total_latency_ms"] <= max_total_latency
    conflicts = bool(batch["conflict_ids"] or batch["blocked_ids"] or batch["retry_ids"])
    all_accepted = bool(batch["accepted_ids"]) and batch["accepted_count"] == len(batch["decisions"])
    ready = scenario["human_signoff"] and budget_ok and all_accepted and not conflicts
    evidence = {"accepted_ids": batch["accepted_ids"], "blocked_ids": batch["blocked_ids"],
                "conflict_ids": batch["conflict_ids"], "retry_ids": batch["retry_ids"],
                "duplicate_count": batch["duplicate_count"], "cost_usd": batch["total_cost_usd"],
                "latency_ms": batch["total_latency_ms"], "budget_ok": budget_ok,
                "human_signoff": scenario["human_signoff"]}
    recommendation = "publish for named human research review" if ready else "hold and resolve exceptions before review"
    limitations = ("The decision is evidence for the supplied fixture and operating limits only. "
                   "It is not proof of future performance, client suitability, investment advice or execution authority.")
    return {"status": "ready" if ready else "blocked", "decision": recommendation,
            "evidence": evidence, "decisions": batch["decisions"],
            "limitations": limitations, "human_signoff_required": not ready}
