def assess_e6_3(update):
    """Resolve a company update and expose changed profile facts."""
    if not isinstance(update,dict) or not {"previous","incoming","aliases","as_of"} <= update.keys():
        raise ValueError("update contract is incomplete")
    p,i=update["previous"],update["incoming"]
    required={"entity_id","legal_name","ticker","exchange","lei","facts","source_id","updated_on"}
    if not isinstance(p,dict) or not isinstance(i,dict) or not required <= p.keys() or not required <= i.keys():
        raise ValueError("profile contract is incomplete")
    if not isinstance(p["facts"],dict) or not isinstance(i["facts"],dict):
        raise ValueError("facts must be dictionaries")
    if i["updated_on"] > update["as_of"]:
        return {"entity_id":None,"changed_facts":{},"unchanged_facts":[],
                "conflicts":["future update"],"resolved_by":"none","source_id":i["source_id"],"profile_status":"blocked"}
    match_by=None; conflict=[]
    if i["lei"] and i["lei"]==p["lei"]:
        match_by="lei"
    elif i["ticker"]==p["ticker"] and i["exchange"]==p["exchange"]:
        match_by="ticker_exchange"
    elif p["entity_id"]==i["entity_id"]:
        match_by="entity_id"
    else:
        conflict.append("entity mismatch")
    aliases=update["aliases"]
    if match_by is None and isinstance(aliases,list) and any(
            isinstance(a,dict) and a.get("alias_ticker")==i["ticker"] and a.get("entity_id")==p["entity_id"] for a in aliases):
        match_by="alias_review"
    changed={k:v for k,v in i["facts"].items() if p["facts"].get(k)!=v}
    unchanged=sorted(k for k,v in i["facts"].items() if p["facts"].get(k)==v)
    resolved=match_by is not None
    return {"entity_id":p["entity_id"] if resolved else None,"changed_facts":changed if resolved else {},
            "unchanged_facts":unchanged if resolved else [],"conflicts":conflict if not resolved else [],
            "resolved_by":match_by or "none","source_id":i["source_id"],
            "profile_status":"updated" if resolved else "conflict"}
