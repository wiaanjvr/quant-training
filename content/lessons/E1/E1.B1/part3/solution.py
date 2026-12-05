def e1_boss_brief(claim,evidence_available,authority_allowed):
    if not isinstance(claim,str) or not claim.strip(): raise ValueError("claim must be a non-empty string")
    if not isinstance(evidence_available,bool) or not isinstance(authority_allowed,bool): raise ValueError("evidence and authority flags must be booleans")
    approved=evidence_available and not authority_allowed
    return {"approved":approved,"role":"research support","limitations":"Generated or historical evidence is not proof of future performance and no autonomous advice or execution is permitted."}
