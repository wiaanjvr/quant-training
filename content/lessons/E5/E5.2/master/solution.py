from math import isfinite

def assess_e5_2(request):
    """Route model traffic through capability, residency, quota and health gates."""
    required={"team","purpose","region","required_capabilities","max_usd","quota_remaining_usd",
              "providers","latency_limit_ms"}
    if not isinstance(request,dict) or not required <= request.keys():
        raise ValueError("request contract is incomplete")
    if not isinstance(request["required_capabilities"],list) or not isinstance(request["providers"],list):
        raise ValueError("capabilities and providers must be lists")
    for name in ("max_usd","quota_remaining_usd","latency_limit_ms"):
        value=request[name]
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)) or value < 0:
            raise ValueError(name+" must be finite and non-negative")
    audit={"team":request["team"],"purpose":request["purpose"],"region":request["region"]}
    if request["max_usd"] > request["quota_remaining_usd"]:
        return {"provider":None,"route":"blocked","reserved_usd":0.0,
                "quota_remaining_usd":request["quota_remaining_usd"],"reason":"team quota exhausted","audit":audit}
    eligible=[]
    required_caps=set(request["required_capabilities"])
    for p in request["providers"]:
        if not {"id","region","capabilities","unit_cost_usd","healthy","supports_schema","max_latency_ms"} <= p.keys():
            raise ValueError("provider contract is incomplete")
        if (p["region"]==request["region"] and required_caps <= set(p["capabilities"]) and p["healthy"] is True
                and p["supports_schema"] is True and p["max_latency_ms"] <= request["latency_limit_ms"]
                and not isinstance(p["unit_cost_usd"],bool) and isinstance(p["unit_cost_usd"],(int,float))
                and isfinite(float(p["unit_cost_usd"])) and p["unit_cost_usd"] >= 0):
            eligible.append(p)
    if not eligible:
        return {"provider":None,"route":"blocked","reserved_usd":0.0,
                "quota_remaining_usd":request["quota_remaining_usd"],
                "reason":"no provider satisfies residency, capability and latency","audit":audit}
    chosen=min(eligible,key=lambda p:(p["unit_cost_usd"],p["id"]))
    return {"provider":chosen["id"],"route":"primary","reserved_usd":float(request["max_usd"]),
            "quota_remaining_usd":float(request["quota_remaining_usd"])-float(request["max_usd"]),
            "reason":"least-cost eligible provider","audit":audit}
