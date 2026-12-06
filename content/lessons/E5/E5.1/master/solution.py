def assess_e5_1(request):
    """Route an AI workload by deadline, durability and safe degradation."""
    required={"request_id","interactive","estimated_ms","deadline_ms","requires_revision","max_queue_age_s"}
    if not isinstance(request,dict) or not required <= request.keys():
        raise ValueError("request contract is incomplete")
    if not isinstance(request["request_id"],str) or not request["request_id"].strip():
        raise ValueError("request_id is required")
    if not isinstance(request["interactive"],bool) or not isinstance(request["requires_revision"],bool):
        raise ValueError("interactive and requires_revision must be boolean")
    for field in ("estimated_ms","deadline_ms","max_queue_age_s"):
        if isinstance(request[field],bool) or not isinstance(request[field],(int,float)) or request[field] < 0:
            raise ValueError(field+" must be non-negative")
    overhead=250
    if request["interactive"]:
        fits=request["estimated_ms"]+overhead <= request["deadline_ms"]
        return {"path":"sync" if fits else "blocked","job_id":None,
                "timeout_ms":min(request["deadline_ms"],request["estimated_ms"]+overhead) if fits else request["deadline_ms"],
                "estimated_slo_met":fits,"degraded_mode":"none" if fits else "research_only_notice",
                "owner":"request_handler"}
    fits=request["max_queue_age_s"] >= 30 and request["estimated_ms"] <= 3600000
    return {"path":"async" if fits else "blocked","job_id":"job:"+request["request_id"] if fits else None,
            "timeout_ms":None,"estimated_slo_met":fits,
            "degraded_mode":"none" if fits else "manual_job_review","owner":"batch_worker"}
