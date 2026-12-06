def e3_boss_secure_hybrid(query, chunks, entitlements, as_of):
    if not isinstance(query,str) or not query or not isinstance(chunks,list) or not isinstance(entitlements,list): raise ValueError("search contract")
    allowed=set(entitlements); terms=set(query.lower().split()); rows=[]
    for row in chunks:
        if row.get("access") in allowed and int(row.get("date","0")[:4])<=as_of:
            score=sum(term in row.get("text","").lower() for term in terms)
            if score: rows.append({**row,"score":score})
    rows.sort(key=lambda row:(-row["score"],row["id"]))
    return {"results":rows[:10],"abstain":not rows,"filter":{"access":sorted(allowed),"as_of":as_of}}
