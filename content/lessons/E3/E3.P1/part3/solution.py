def e3_p1_search(query, chunks, entitlement, k):
    if not isinstance(query,str) or not query or not isinstance(chunks,list) or not chunks or not isinstance(entitlement,str) or not isinstance(k,int) or k<=0: raise ValueError("search contract required")
    terms=set(query.lower().split()); rows=[]
    for row in chunks:
        if row.get("access")!=entitlement: continue
        score=sum(row.get("text","").lower().split().count(term) for term in terms)/max(1,len(row.get("text","").split()))
        rows.append({**row,"score":score})
    rows.sort(key=lambda row:(-row["score"],row["chunk_id"]))
    return {"results":rows[:k],"candidate_count":len(rows),"entitlement":entitlement}

def e3_p1_answer(question, chunks, entitlement, citation_id):
    search=e3_p1_search(question,chunks,entitlement,3)
    supported=next((row for row in search["results"] if row["chunk_id"]==citation_id),None)
    return {"answer_state":"answer" if supported else "abstain","citations":[citation_id] if supported else [],
            "retrieved_ids":[row["chunk_id"] for row in search["results"]],
            "metrics":{"recall_at_3":1.0 if supported else 0.0,"mrr":1.0 if supported in search["results"][:1] else 0.0},
            "limitations":"the result is source and entitlement bounded; it is not advice or a current-state oracle"}
