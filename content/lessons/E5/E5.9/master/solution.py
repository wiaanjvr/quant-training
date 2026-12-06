from math import isfinite

def assess_e5_9(release):
    """Advance, hold or roll back a staged AI release from explicit checks."""
    if not isinstance(release,dict) or not {"version","previous_version","mode","exposure_percent","checks","thresholds","incident"} <= release.keys():
        raise ValueError("release contract is incomplete")
    if release["mode"] not in {"shadow","canary","full"}:
        raise ValueError("unknown release mode")
    exposure=release["exposure_percent"]
    if isinstance(exposure,bool) or not isinstance(exposure,(int,float)) or not 0 <= exposure <= 100:
        raise ValueError("exposure_percent must be from zero to one hundred")
    failed=[]
    thresholds=release["thresholds"]
    for check in release["checks"]:
        if not isinstance(check,dict) or not {"name","value","higher_is_better"} <= check.keys():
            raise ValueError("check contract is incomplete")
        if check["name"] not in thresholds:
            raise ValueError("threshold is missing for "+check["name"])
        value,limit=check["value"],thresholds[check["name"]]
        if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(float(x)) for x in (value,limit)):
            raise ValueError("check values must be finite")
        ok=value >= limit if check["higher_is_better"] else value <= limit
        if not ok: failed.append(check["name"])
    critical=release["incident"] is not None
    if critical: action="incident"
    elif failed and release["mode"] in {"canary","full"}: action="rollback"
    elif release["mode"]=="shadow": action="hold"
    else: action="advance"
    previous=release["previous_version"]
    pointer=previous if action in {"rollback","incident"} else release["version"]
    degraded="retrieval_only_notice" if action in {"rollback","incident"} else "none"
    return {"action":action,"failed_checks":sorted(failed),"release_pointer":pointer,
            "degraded_mode":degraded,"exposure_percent":0 if action in {"rollback","incident"} else exposure,
            "owner":"incident_commander" if critical else "release_manager",
            "runbook_ids":["rb-"+x.replace("_","-") for x in sorted(set(failed))]+(["rb-incident"] if critical else [])}
