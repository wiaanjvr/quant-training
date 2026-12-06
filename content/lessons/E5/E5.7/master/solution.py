def assess_e5_7(payload):
    """Minimise personal data before any AI-provider request."""
    required={"purpose","region","provider_regions","record","required_fields","labels","retention_days","approval_owner"}
    if not isinstance(payload,dict) or not required <= payload.keys():
        raise ValueError("payload contract is incomplete")
    if payload["purpose"] not in {"research","client_report"}:
        raise ValueError("purpose is not permitted")
    if not isinstance(payload["record"],dict) or any(not isinstance(payload[x],list) for x in ("provider_regions","required_fields","labels")):
        raise ValueError("record and policy lists are required")
    if isinstance(payload["retention_days"],bool) or not isinstance(payload["retention_days"],int) or payload["retention_days"] < 0:
        raise ValueError("retention_days must be a non-negative integer")
    approved=isinstance(payload["approval_owner"],str) and bool(payload["approval_owner"].strip())
    removed=sorted(set(payload["record"])-set(payload["required_fields"]))
    minimised={k:payload["record"][k] for k in payload["required_fields"] if k in payload["record"]}
    redactions=0
    for key,value in list(minimised.items()):
        if any(value==label for label in payload["labels"]):
            minimised[key]="[REDACTED]"; redactions += 1
    if payload["region"] not in payload["provider_regions"]:
        return {"allowed":False,"minimised_record":{},"removed_fields":removed,"redactions":redactions,
                "region":payload["region"],"retention_days":payload["retention_days"],
                "policy_reason":"provider region is not permitted","requires_human":True}
    if (payload["purpose"]=="client_report" and not approved) or (payload["retention_days"] > 7 and not approved):
        reason="human approval is required for client communication or extended retention"
        return {"allowed":False,"minimised_record":minimised,"removed_fields":removed,"redactions":redactions,
                "region":payload["region"],"retention_days":payload["retention_days"],
                "policy_reason":reason,"requires_human":True}
    return {"allowed":True,"minimised_record":minimised,"removed_fields":removed,"redactions":redactions,
            "region":payload["region"],"retention_days":payload["retention_days"],
            "policy_reason":"minimised request within region and retention policy","requires_human":False}
