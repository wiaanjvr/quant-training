from hashlib import sha256
from math import isfinite

def assess_e5_3(request):
    """Reduce an AI trace to useful, privacy-safe operational evidence."""
    if not isinstance(request,dict) or not {"trace_id","purpose","spans","retention_days"} <= request.keys():
        raise ValueError("trace contract is incomplete")
    if isinstance(request["retention_days"],bool) or not isinstance(request["retention_days"],int) or not 0 <= request["retention_days"] <= 30:
        raise ValueError("retention_days must be from zero to thirty")
    spans=[]; seen=set(); safe=[]
    required={"span_id","parent_id","kind","duration_ms","tokens","cost_usd","status","prompt","client_number","source_id"}
    for span in request["spans"]:
        if not isinstance(span,dict) or not required <= span.keys() or span["span_id"] in seen:
            raise ValueError("span contract is incomplete or duplicated")
        if span["kind"] not in {"retrieve","model","tool","verify"}:
            raise ValueError("unknown span kind")
        for metric in ("duration_ms","tokens","cost_usd"):
            if isinstance(span[metric],bool) or not isinstance(span[metric],(int,float)) or not isfinite(float(span[metric])) or span[metric] < 0:
                raise ValueError(metric+" must be finite and non-negative")
        seen.add(span["span_id"])
        principal=sha256(str(span["client_number"]).encode()).hexdigest()[:12] if span["client_number"] is not None else None
        safe.append({"span_id":span["span_id"],"parent_id":span["parent_id"],"kind":span["kind"],
                     "duration_ms":span["duration_ms"],"tokens":span["tokens"],"cost_usd":span["cost_usd"],
                     "status":span["status"],"source_id":span["source_id"],"principal_hash":principal})
    if any(span["parent_id"] is not None and span["parent_id"] not in seen for span in safe):
        raise ValueError("parent span does not exist")
    return {"trace_id":request["trace_id"],"purpose":request["purpose"],"spans":safe,
            "span_count":len(safe),"duration_ms":max((x["duration_ms"] for x in safe),default=0),
            "tokens":sum(x["tokens"] for x in safe),"cost_usd":sum(x["cost_usd"] for x in safe),
            "privacy_events":sum("prompt" in x for x in request["spans"])+sum(x["client_number"] is not None for x in request["spans"])}
