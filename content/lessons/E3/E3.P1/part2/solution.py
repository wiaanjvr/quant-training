def e3_p1_search(query, chunks, entitlement, k):
    if not isinstance(query,str) or not query or not isinstance(chunks,list) or not chunks or not isinstance(entitlement,str) or not isinstance(k,int) or k<=0: raise ValueError("search contract required")
    terms=set(query.lower().split()); rows=[]
    for row in chunks:
        if row.get("access")!=entitlement: continue
        score=sum(row.get("text","").lower().split().count(term) for term in terms)/max(1,len(row.get("text","").split()))
        rows.append({**row,"score":score})
    rows.sort(key=lambda row:(-row["score"],row["chunk_id"]))
    return {"results":rows[:k],"candidate_count":len(rows),"entitlement":entitlement}
