def analyze_e4_4_master(state):
    """Reconcile a checkpoint, idempotent updates and scoped memory."""
    if not isinstance(state, dict) or not isinstance(state.get("checkpoint"),dict):
        raise ValueError("checkpoint is required")
    cp=state["checkpoint"]
    if not {"version","next_step","completed","status"} <= cp.keys():
        raise ValueError("checkpoint contract is incomplete")
    if isinstance(cp["version"],bool) or not isinstance(cp["version"],int) or cp["version"] < 0:
        raise ValueError("checkpoint version must be non-negative")
    if not isinstance(cp["completed"],list) or cp["status"] not in {"ready","blocked","done"}:
        raise ValueError("invalid checkpoint state")
    scope=state.get("scope"); day=state.get("as_of")
    if not isinstance(scope,str) or not isinstance(day,int) or isinstance(day,bool):
        raise ValueError("scope and as_of are required")
    completed=list(cp["completed"]); conflicts=[]; version=cp["version"]; seen={}
    resumable=cp["status"]=="ready"
    if resumable:
        for update in state.get("updates",[]):
            if not isinstance(update,dict) or not {"version","operation_id","result"} <= update.keys():
                raise ValueError("update contract is incomplete")
            if update["version"] != version:
                conflicts.append(update["operation_id"]); continue
            op=update["operation_id"]
            if op in seen and seen[op] != update["result"]:
                conflicts.append(op); continue
            seen[op]=update["result"]
            if update["result"] not in completed:
                completed.append(update["result"])
            version += 1
        recalled=[]
        for item in state.get("memory",[]):
            if not isinstance(item,dict) or not {"key","scope","valid_until","value"} <= item.keys():
                raise ValueError("memory record is incomplete")
            if item["scope"]==scope and item["valid_until"] >= day:
                recalled.append({"key":item["key"],"value":item["value"]})
    else:
        recalled=[]
    return {"final_version":version,"completed":completed,"conflicts":sorted(set(conflicts)),
            "recalled":recalled,"next_step":cp["next_step"],
            "resumable":resumable and not conflicts}
