from math import isfinite
import json

def analyze_e4_8_master(workflow):
    """Join typed worker messages without hiding conflicts or coordination cost."""
    if not isinstance(workflow,dict) or not {"expected_tasks","messages","max_cost_usd","max_latency_ms"} <= workflow.keys():
        raise ValueError("workflow contract is incomplete")
    expected=workflow["expected_tasks"]
    if not isinstance(expected,list) or not expected or not all(isinstance(x,str) for x in expected):
        raise ValueError("expected_tasks must be a non-empty id list")
    seen={}; conflicts=[]; duplicates=0; accepted=[]
    cost=latency=0.0
    for message in workflow["messages"]:
        required={"task","role","company_id","claim","source_id","cost_usd","latency_ms"}
        if not isinstance(message,dict) or not required <= message.keys():
            raise ValueError("worker message is incomplete")
        for metric in ("cost_usd","latency_ms"):
            value=message[metric]
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)) or value < 0:
                raise ValueError(metric+" must be finite and non-negative")
        task=message["task"]
        fingerprint=json.dumps(message,sort_keys=True)
        if task in seen:
            if seen[task] != fingerprint: conflicts.append(task)
            else: duplicates += 1
            continue
        seen[task]=fingerprint; accepted.append(dict(message))
        cost += float(message["cost_usd"]); latency=max(latency,float(message["latency_ms"]))
    companies={m["company_id"] for m in accepted}
    tasks={m["task"] for m in accepted}
    missing=sorted(set(expected)-tasks)
    extra=sorted(tasks-set(expected))
    over=(cost > workflow["max_cost_usd"] or latency > workflow["max_latency_ms"])
    reviews=sum(m["role"]=="review" for m in accepted)
    conflicts=sorted(set(conflicts))
    ready=not (missing or extra or conflicts or over) and reviews==1 and len(companies)==1
    return {"accepted":accepted,"missing_tasks":missing,"conflicts":conflicts,
            "duplicates":duplicates,"cost_usd":cost,"latency_ms":latency,
            "over_budget":over,"ready":ready}
