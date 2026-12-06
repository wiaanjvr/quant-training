def analyze_e4_6_master(operations):
    """Classify operation failures and permit only bounded idempotent retries."""
    if not isinstance(operations,list) or not operations:
        raise ValueError("operations must be a non-empty list")
    accepted,retry,escalated,omitted=[],[],[],[]
    attempts_added=0; seen=set()
    for op in operations:
        if not isinstance(op,dict) or not {"id","outcome","idempotent","attempts_used","max_attempts"} <= op.keys():
            raise ValueError("operation contract is incomplete")
        if not isinstance(op["id"],str) or not op["id"].strip() or op["id"] in seen:
            raise ValueError("operation ids must be unique")
        if op["outcome"] not in {"success","timeout","invalid","denied","not_found"} or not isinstance(op["idempotent"],bool):
            raise ValueError("outcome or idempotency is invalid")
        if any(isinstance(op[x],bool) or not isinstance(op[x],int) or op[x] < 0 for x in ("attempts_used","max_attempts")):
            raise ValueError("attempt counts must be non-negative integers")
        seen.add(op["id"])
        if op["outcome"]=="success" and "result" in op:
            accepted.append({"id":op["id"],"result":op["result"]})
        elif op["outcome"]=="timeout" and op["idempotent"] and op["attempts_used"] < op["max_attempts"]:
            retry.append(op["id"]); attempts_added += 1
        elif op["outcome"]=="timeout":
            escalated.append(op["id"])
        else:
            omitted.append(op["id"])
    complete={x["id"] for x in accepted}; incomplete=sorted((seen-complete)-set(retry))
    return {"accepted":accepted,"retry_ids":retry,"escalated_ids":escalated,
            "omitted_ids":omitted,"incomplete_report":incomplete,"attempts_added":attempts_added}
