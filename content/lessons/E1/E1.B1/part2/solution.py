def e1_boss_invention_check(evidence,summary):
    if not isinstance(evidence,(list,tuple)) or not evidence: raise ValueError("evidence must be a non-empty list")
    if not isinstance(summary,str): raise ValueError("summary must be a string")
    supported=any(isinstance(item,str) and item and item in summary for item in evidence)
    return {"evidence_count":len(evidence),"supported":supported,"hallucination_risk":not supported}
