def analyze_e4_3_master(plan):
    """Resolve a deterministic plan under explicit step and cost budgets."""
    if not isinstance(plan, dict) or not isinstance(plan.get("tasks"), list) or not plan["tasks"]:
        raise ValueError("tasks must be a non-empty list")
    max_steps, max_cost = plan.get("max_steps"), plan.get("max_cost_usd")
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError("max_steps must be positive")
    if isinstance(max_cost, bool) or not isinstance(max_cost, (int,float)) or max_cost < 0:
        raise ValueError("max_cost_usd must be non-negative")
    ids, tasks = set(), {}
    for task in plan["tasks"]:
        required={"id","depends_on","cost_usd","priority","verified"}
        if not isinstance(task,dict) or not required <= task.keys():
            raise ValueError("task contract is incomplete")
        if not isinstance(task["id"],str) or not task["id"].strip() or task["id"] in ids:
            raise ValueError("task ids must be unique")
        if not isinstance(task["depends_on"],list) or not all(isinstance(x,str) for x in task["depends_on"]):
            raise ValueError("dependencies must be ids")
        if isinstance(task["cost_usd"],bool) or not isinstance(task["cost_usd"],(int,float)) or task["cost_usd"] < 0:
            raise ValueError("task cost must be non-negative")
        if isinstance(task["priority"],bool) or not isinstance(task["priority"],int):
            raise ValueError("priority must be integer")
        if not isinstance(task["verified"],bool):
            raise ValueError("verified must be boolean")
        ids.add(task["id"]); tasks[task["id"]]=task
    completed, blocked, pending, cost, reason = [], [], set(ids), 0.0, "complete"
    while pending:
        impossible={i for i in pending if any(dep not in ids for dep in tasks[i]["depends_on"])}
        cycle={i for i in pending if all(dep not in completed for dep in tasks[i]["depends_on"] if dep in ids) and tasks[i]["depends_on"]}
        if impossible:
            blocked.extend(sorted(impossible)); reason="dependency"; break
        ready=sorted((tasks[i] for i in pending if all(d in completed for d in tasks[i]["depends_on"])),
                     key=lambda t:(t["priority"],t["id"]))
        if not ready:
            blocked.extend(sorted(pending)); reason="dependency"; break
        if len(completed) >= max_steps:
            reason="step_budget"; break
        task=ready[0]
        if cost + task["cost_usd"] > max_cost:
            reason="cost_budget"; break
        completed.append(task["id"]); pending.remove(task["id"]); cost += task["cost_usd"]
    if pending and reason == "complete":
        reason="step_budget"
    return {"completed":completed,"blocked":sorted(blocked),"step_count":len(completed),
            "cost_usd":cost,"remaining_budget_usd":float(max_cost)-cost,
            "stop_reason":"dependency" if reason=="dependency" else reason}
