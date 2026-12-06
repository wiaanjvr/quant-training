def rag_trace(query, archive, as_of_year, entitlements):
    if not isinstance(query,str) or not query.strip() or not isinstance(archive,list) or not archive or not isinstance(as_of_year,int) or not isinstance(entitlements,list):
        raise ValueError("query, archive, year and entitlements required")
    allowed=set(entitlements); terms=set(query.lower().split())
    eligible=[]
    for row in archive:
        if not isinstance(row,dict) or not all(k in row for k in ("id","text","year","access")): raise ValueError("complete source metadata required")
        if row["access"] in allowed and row["year"]<=as_of_year:
            score=sum(term in row["text"].lower() for term in terms)
            eligible.append({"id":row["id"],"text":row["text"],"score":score,"year":row["year"]})
    eligible.sort(key=lambda row:(-row["score"],-row["year"],row["id"]))
    ids=[row["id"] for row in eligible if row["score"]>0][:3]
    return {"retrieved_ids":ids,"answer_state":"grounded" if ids else "abstain","as_of_year":as_of_year}
