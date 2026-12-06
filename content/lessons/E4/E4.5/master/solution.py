from math import isfinite

def analyze_e4_5_master(comparison):
    """Compare framework adapters at the domain-output boundary."""
    if not isinstance(comparison,dict) or set(("pydantic","strands"))-comparison.keys():
        raise ValueError("both adapter results are required")
    outputs=[]
    for name in ("pydantic","strands"):
        out=comparison[name]
        if not isinstance(out,dict) or not {"sources","claims","invalid_tools","latency_ms","cost_usd","status"} <= out.keys():
            raise ValueError("adapter output is incomplete")
        if not isinstance(out["sources"],list) or not isinstance(out["claims"],list):
            raise ValueError("sources and claims must be lists")
        for metric in ("latency_ms","cost_usd"):
            if isinstance(out[metric],bool) or not isinstance(out[metric],(int,float)) or not isfinite(float(out[metric])) or out[metric] < 0:
                raise ValueError(metric+" must be non-negative and finite")
        normalised=[(c.get("claim"),c.get("source_id")) for c in out["claims"] if isinstance(c,dict)]
        if len(normalised)!=len(out["claims"]) or any(not x[0] or not x[1] for x in normalised):
            raise ValueError("each claim needs claim and source_id")
        outputs.append({"status":out["status"],"sources":sorted(out["sources"]),
                        "claims":sorted(normalised),"invalid_tools":out["invalid_tools"],
                        "latency":float(out["latency_ms"]),"cost":float(out["cost_usd"])})
    p,s=outputs
    portable=(p["status"]==s["status"]=="complete" and p["sources"]==s["sources"]
              and p["claims"]==s["claims"] and p["invalid_tools"]==s["invalid_tools"]==0)
    score_p=p["cost"]+0.0001*p["latency"]; score_s=s["cost"]+0.0001*s["latency"]
    selected="pydantic" if portable and score_p <= score_s else "strands" if portable else "blocked"
    evidence="same typed domain evidence and no invalid tools" if portable else "adapter outputs differ or are incomplete"
    return {"portable":portable,"selected":selected,"evidence":evidence,
            "cost_tradeoff":s["cost"]-p["cost"],"latency_tradeoff":s["latency"]-p["latency"]}
