def assess_e6_2(query):
    """Assemble an attributed archive answer from permitted, current passages."""
    if not isinstance(query,dict) or not {"question","as_of","scope","passages","max_sources"} <= query.keys():
        raise ValueError("query contract is incomplete")
    if not isinstance(query["question"],str) or not query["question"].strip():
        raise ValueError("question must be text")
    if isinstance(query["max_sources"],bool) or not isinstance(query["max_sources"],int) or query["max_sources"] < 1:
        raise ValueError("max_sources must be positive")
    eligible=[]
    for p in query["passages"]:
        if not isinstance(p,dict) or not {"id","scope","published_on","permitted","superseded","text","claim_keys","relevance"} <= p.keys():
            raise ValueError("passage contract is incomplete")
        if not isinstance(p["permitted"],bool) or not isinstance(p["superseded"],bool):
            raise ValueError("passage flags must be boolean")
        if isinstance(p["relevance"],bool) or not isinstance(p["relevance"],(int,float)):
            raise ValueError("relevance must be numeric")
        if p["scope"]==query["scope"] and p["permitted"] and not p["superseded"] and p["published_on"] <= query["as_of"]:
            eligible.append(p)
    eligible.sort(key=lambda p:(-p["relevance"],p["id"]))
    selected=eligible[:query["max_sources"]]
    citations=[{"id":p["id"],"published_on":p["published_on"]} for p in selected]
    claim_keys=sorted({k for p in selected for k in p["claim_keys"]})
    abstained=not selected
    return {"answer_ids":[p["id"] for p in selected],"citations":citations,"claim_keys":claim_keys,
            "abstained":abstained,"reason":"no permitted current evidence" if abstained else "research answer from dated sources",
            "scope":query["scope"],"human_review_required":abstained or bool(selected)}
