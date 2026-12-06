from math import isfinite

def assess_e5_5(draft):
    """Verify generated claims and recompute numeric agreement with evidence."""
    if not isinstance(draft,dict) or not isinstance(draft.get("claims"),list) or not isinstance(draft.get("evidence"),list):
        raise ValueError("claims and evidence lists are required")
    by_evidence={}
    for item in draft["evidence"]:
        if not isinstance(item,dict) or not {"id","value","text","currency","period","valid_through","verified"} <= item.keys():
            raise ValueError("evidence contract is incomplete")
        if item["id"] in by_evidence: raise ValueError("evidence ids must be unique")
        by_evidence[item["id"]]=item
    safe=[]; unsupported=[]; mismatches=[]; stale=[]; seen=set()
    for claim in draft["claims"]:
        if not isinstance(claim,dict) or not {"id","type","text","value","evidence_id","as_of"} <= claim.keys() or claim["id"] in seen:
            raise ValueError("claim contract is incomplete or duplicated")
        seen.add(claim["id"]); evidence=by_evidence.get(claim["evidence_id"])
        if evidence is None or evidence["verified"] is not True or not claim["text"]:
            unsupported.append(claim["id"]); continue
        if claim["as_of"] > evidence["valid_through"]:
            stale.append(claim["id"]); continue
        if claim["type"]=="numeric":
            if (isinstance(claim["value"],bool) or not isinstance(claim["value"],(int,float))
                    or not isfinite(float(claim["value"])) or claim["value"] != evidence["value"]):
                mismatches.append(claim["id"]); continue
        elif claim["type"]!="text":
            raise ValueError("claim type must be numeric or text")
        safe.append(claim["id"])
    return {"verified":not (unsupported or mismatches or stale),"unsupported_ids":sorted(unsupported),
            "mismatches":sorted(mismatches),"stale_ids":sorted(stale),
            "requires_human":bool(unsupported or mismatches or stale),"safe_claim_ids":sorted(safe)}
