from math import ceil, isfinite

def assess_e5_8(report):
    """Attribute all production cost and latency to useful accepted output."""
    if not isinstance(report,dict) or not {"runs","review_hourly_usd","quality_target"} <= report.keys():
        raise ValueError("report contract is incomplete")
    if not isinstance(report["runs"],list) or not report["runs"]:
        raise ValueError("runs must be a non-empty list")
    if isinstance(report["review_hourly_usd"],bool) or report["review_hourly_usd"] < 0:
        raise ValueError("review rate must be non-negative")
    target=report["quality_target"]
    if isinstance(target,bool) or not 0 <= target <= 1: raise ValueError("quality_target is out of range")
    required={"id","accepted","model_usd","retrieval_usd","tokens","latency_ms","review_minutes","cached_tokens","route"}
    total=0.0; accepted=0; by_route={}; lat=[]; cache=0
    for run in report["runs"]:
        if not isinstance(run,dict) or not required <= run.keys() or run["route"] not in {"small","large","cached"}:
            raise ValueError("run contract is incomplete")
        if not isinstance(run["accepted"],bool): raise ValueError("accepted must be boolean")
        for metric in ("model_usd","retrieval_usd","tokens","latency_ms","review_minutes","cached_tokens"):
            value=run[metric]
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)) or value < 0:
                raise ValueError(metric+" must be finite and non-negative")
        cost=float(run["model_usd"])+float(run["retrieval_usd"])+(float(run["review_minutes"])/60)*float(report["review_hourly_usd"])
        total += cost; by_route[run["route"]]=by_route.get(run["route"],0.0)+cost
        accepted += int(run["accepted"]); lat.append(float(run["latency_ms"])); cache += int(run["cached_tokens"])
    rate=accepted/len(report["runs"]); unit=total/accepted if accepted else None
    p95=sorted(lat)[ceil(.95*len(lat))-1]
    decision="insufficient" if not accepted else "keep" if rate >= target and unit <= 1.50 else "optimise"
    return {"total_cost_usd":total,"accepted_count":accepted,"unit_cost_usd":unit,"acceptance_rate":rate,
            "p95_latency_ms":p95,"cost_by_route":by_route,"cache_savings_tokens":cache,"decision":decision}
