def e2_boss_budget(document_count,cost_per_document,cost_budget,latency_ms,latency_budget_ms):
    values=(document_count,cost_per_document,cost_budget,latency_ms,latency_budget_ms)
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or v<0 for v in values): raise ValueError("budget values must be non-negative")
    total_cost=document_count*cost_per_document
    return {"total_cost":total_cost,"within_cost_budget":total_cost<=cost_budget,"within_latency_budget":latency_ms<=latency_budget_ms}
