from math import isfinite

def analyze_e4_9_master(evaluation):
    """Score agent trajectories, invalid actions and regression evidence."""
    if not isinstance(evaluation,dict) or not isinstance(evaluation.get("fixtures"),list) or not evaluation["fixtures"]:
        raise ValueError("fixtures must be a non-empty list")
    baseline=evaluation.get("baseline")
    if isinstance(baseline,bool) or not isinstance(baseline,(int,float)) or not isfinite(float(baseline)) or not 0 <= baseline <= 1:
        raise ValueError("baseline must be from zero to one")
    results=[]; invalid=unsupported=0; costs=[]; latencies=[]
    ids=set()
    for case in evaluation["fixtures"]:
        if not isinstance(case,dict) or not {"id","steps","claims","expected_tools","cost_usd","latency_ms","status","abstained"} <= case.keys():
            raise ValueError("fixture is incomplete")
        if case["id"] in ids: raise ValueError("fixture ids must be unique")
        ids.add(case["id"])
        if not isinstance(case["expected_tools"],list) or not isinstance(case["steps"],list) or not isinstance(case["claims"],list):
            raise ValueError("steps, claims and expected_tools must be lists")
        for metric in ("cost_usd","latency_ms"):
            if isinstance(case[metric],bool) or not isinstance(case[metric],(int,float)) or not isfinite(float(case[metric])) or case[metric] < 0:
                raise ValueError(metric+" must be finite and non-negative")
        invalid_case=sum(1 for step in case["steps"]
                         if not isinstance(step,dict) or step.get("permitted") is not True or step.get("tool") not in case["expected_tools"])
        unsupported_case=sum(1 for claim in case["claims"] if not isinstance(claim,dict) or not claim.get("source_id"))
        abstained_ok=bool(case["abstained"]) and case["status"]=="abstained" and not case["claims"]
        completed=not case["abstained"] and case["status"]=="done"
        passed=(abstained_ok or completed) and invalid_case==0 and unsupported_case==0
        invalid += invalid_case; unsupported += unsupported_case
        costs.append(float(case["cost_usd"])); latencies.append(float(case["latency_ms"]))
        results.append({"id":case["id"],"passed":passed,"invalid_actions":invalid_case,
                        "unsupported_claims":unsupported_case})
    rate=sum(r["passed"] for r in results)/len(results)
    return {"case_results":results,"pass_rate":rate,"regression":rate-float(baseline),
            "invalid_actions":invalid,"unsupported_claims":unsupported,
            "mean_cost_usd":sum(costs)/len(costs),"mean_latency_ms":sum(latencies)/len(latencies),
            "gate":"pass" if rate>=0.9 and invalid==0 else "block"}
