import json
from math import isfinite

def assess_e6_9(workflow):
    """Join research-team tasks with checkpoints, conflicts and budgets."""
    required={"company_id","as_of","tasks","cost_budget_usd","latency_budget_ms","human_reviewer"}
    if not isinstance(workflow,dict) or not required <= workflow.keys() or not isinstance(workflow["tasks"],list):
        raise ValueError("workflow contract is incomplete")
    seen={}; completed=[]; retry=[]; blocked=[]; conflict=[]; duplicates=0; cost=0.; critical=0.
    for task in workflow["tasks"]:
        fields={"id","role","company_id","as_of","status","source_ids","cost_usd","latency_ms","idempotency_key","revision"}
        if not isinstance(task,dict) or not fields <= task.keys():
            raise ValueError("task contract is incomplete")
        if task["role"] not in {"retrieval","calculation","challenge","draft"} or task["status"] not in {"accepted","timeout","conflict","blocked"}:
            raise ValueError("task role or status is invalid")
        fingerprint=json.dumps({k:v for k,v in task.items() if k!="id"},sort_keys=True)
        key=task["idempotency_key"]
        if key in seen:
            if seen[key]!=fingerprint: conflict.append(task["id"])
            else: duplicates += 1
            continue
        seen[key]=fingerprint
        if task["company_id"]!=workflow["company_id"] or task["as_of"]!=workflow["as_of"] or not task["source_ids"]:
            blocked.append(task["id"]); continue
        if task["status"]=="accepted":
            completed.append(task); cost += task["cost_usd"]; critical=max(critical,task["latency_ms"])
        elif task["status"]=="timeout": retry.append(task["id"])
        elif task["status"]=="conflict": conflict.append(task["id"])
        else: blocked.append(task["id"])
    roles={x["role"] for x in completed}
    ready=(roles=={"retrieval","calculation","challenge","draft"} and not retry and not blocked and not conflict
           and cost <= workflow["cost_budget_usd"] and critical <= workflow["latency_budget_ms"]
           and isinstance(workflow["human_reviewer"],str) and bool(workflow["human_reviewer"].strip()))
    return {"ready":ready,"completed_roles":sorted(roles),"retry_ids":sorted(retry),
            "blocked_ids":sorted(blocked),"conflict_ids":sorted(set(conflict)),"duplicate_count":duplicates,
            "cost_usd":cost,"critical_latency_ms":critical,
            "next_action":"human research review" if ready else "resolve workflow exceptions",
            "authority":"research_support"}
