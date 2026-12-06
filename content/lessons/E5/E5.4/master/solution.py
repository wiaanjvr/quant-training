from math import isfinite

def assess_e5_4(evaluation):
    """Evaluate offline and sampled online cases by slice and criticality."""
    if not isinstance(evaluation,dict) or not {"cases","baseline_rate","minimum_slice_rate","critical_slices","online_sampled"} <= evaluation.keys():
        raise ValueError("evaluation contract is incomplete")
    for name in ("baseline_rate","minimum_slice_rate"):
        value=evaluation[name]
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)) or not 0 <= value <= 1:
            raise ValueError(name+" must be from zero to one")
    if not isinstance(evaluation["cases"],list) or not evaluation["cases"]:
        raise ValueError("cases must be a non-empty list")
    seen=set(); groups={}; passed=0; critical=[]; privacy=[]; fixtures=[]
    for case in evaluation["cases"]:
        if not isinstance(case,dict) or not {"id","slice","passed","critical","source_verified","feedback_id","privacy_reviewed"} <= case.keys():
            raise ValueError("case contract is incomplete")
        if case["id"] in seen: raise ValueError("case ids must be unique")
        seen.add(case["id"])
        if any(not isinstance(case[x],bool) for x in ("passed","critical","source_verified","privacy_reviewed")):
            raise ValueError("case flags must be boolean")
        groups.setdefault(case["slice"],[]).append(case)
        passed += case["passed"]
        if case["critical"] and not case["passed"]: critical.append(case["id"])
        if case["id"] in evaluation["online_sampled"] and not case["privacy_reviewed"]: privacy.append(case["id"])
        if case["feedback_id"] and (not case["privacy_reviewed"]): privacy.append(case["id"])
        if case["feedback_id"] and case["privacy_reviewed"]: fixtures.append(case["id"])
        if not case["source_verified"]: critical.append(case["id"])
    rates={k:sum(c["passed"] for c in v)/len(v) for k,v in sorted(groups.items())}
    overall=passed/len(evaluation["cases"])
    weak=[k for k,v in rates.items() if v < evaluation["minimum_slice_rate"]]
    critical=sorted(set(critical)); privacy=sorted(set(privacy)); fixtures=sorted(fixtures)
    reasons=[]
    if overall < .9: reasons.append("overall rate below 0.90")
    if weak: reasons.append("weak slices: "+",".join(weak))
    if critical: reasons.append("critical or source failure")
    if privacy: reasons.append("privacy review missing")
    release=not reasons
    return {"release":release,"overall_rate":overall,"slice_rates":rates,
            "critical_failures":critical,"privacy_failures":privacy,
            "regression":overall-float(evaluation["baseline_rate"]),
            "new_fixture_ids":fixtures,"reasons":reasons}
