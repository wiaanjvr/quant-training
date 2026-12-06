def analyze_e4_1_master(run):
    """Execute a bounded, auditable model action trace."""
    if not isinstance(run, dict) or not isinstance(run.get("question"), str) or not run["question"].strip():
        raise ValueError("question must be non-empty text")
    limit, actions = run.get("max_steps"), run.get("actions")
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("max_steps must be a positive integer")
    if not isinstance(actions, list) or not actions:
        raise ValueError("actions must be a non-empty list")
    answer, reason, queries, citations = None, "step_budget", [], []
    executed = 0
    for action in actions[:limit]:
        executed += 1
        if not isinstance(action, dict) or action.get("kind") not in {"retrieve", "finish", "abstain"}:
            reason = "blocked"
            break
        if action.get("permitted") is not True:
            reason = "blocked"
            break
        if action["kind"] == "retrieve":
            query = action.get("query")
            if not isinstance(query, str) or not query.strip():
                reason = "blocked"
                break
            queries.append(query.strip())
        elif action["kind"] == "finish":
            claim, cited = action.get("claim"), action.get("citations")
            if (not isinstance(claim, str) or not claim.strip()
                    or not isinstance(cited, list) or not cited
                    or not all(isinstance(x, str) and x.strip() for x in cited)):
                reason = "blocked"
                break
            answer, citations, reason = claim.strip(), list(cited), "finished"
            break
        else:
            reason = "abstained"
            break
    return {"answer": answer, "stop_reason": reason, "executed_steps": executed,
            "queries": queries, "citations": citations,
            "review_required": reason != "finished"}
