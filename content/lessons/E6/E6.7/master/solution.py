def assess_e6_7(memo):
    """Reconcile memo figures and preserve analyst ownership of thesis."""
    if not isinstance(memo,dict) or not {"facts","draft","analyst","thesis_owner","requires_suitability"} <= memo.keys():
        raise ValueError("memo contract is incomplete")
    if not isinstance(memo["facts"],dict) or not isinstance(memo["draft"],list):
        raise ValueError("facts and draft are typed collections")
    matched=[]; mismatches=[]; unsupported=[]
    for claim in memo["draft"]:
        if not isinstance(claim,dict) or not {"key","value","unit","period","text","claim_type"} <= claim.keys():
            raise ValueError("draft claim is incomplete")
        if claim["claim_type"]=="fact":
            fact=memo["facts"].get(claim["key"])
            if fact is None or not fact.get("verified") or not fact.get("source_id"):
                unsupported.append(claim["key"]); continue
            if (claim["value"]!=fact["value"] or claim["unit"]!=fact["unit"] or claim["period"]!=fact["period"]):
                mismatches.append(claim["key"]); continue
            matched.append(claim["key"])
        elif claim["claim_type"] in {"scenario","thesis"}:
            if not memo["analyst"] or not memo["thesis_owner"] or memo["analyst"]!=memo["thesis_owner"]:
                unsupported.append(claim["key"])
            else:
                matched.append(claim["key"])
        else:
            raise ValueError("unknown claim type")
    ready=not mismatches and not unsupported and bool(matched)
    return {"ready_for_review":ready,"matched_ids":sorted(matched),"mismatches":sorted(mismatches),
            "unsupported_ids":sorted(unsupported),"analyst_owner":memo["thesis_owner"],
            "thesis_boundary":"analyst owns scenarios and thesis; draft is research support",
            "requires_suitability":bool(memo["requires_suitability"])}
