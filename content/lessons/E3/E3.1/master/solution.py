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

def retrieve_and_label(queries, archive, as_of_year, entitlements):
    if not isinstance(queries,list) or not queries: raise ValueError("queries required")
    rows=[{"query":query,**rag_trace(query,archive,as_of_year,entitlements)} for query in queries]
    return {"rows":rows,"abstentions":sum(row["answer_state"]=="abstain" for row in rows)}

def audit_rag_run(queries, archive, as_of_year, entitlements, required_queries):
    report=retrieve_and_label(queries,archive,as_of_year,entitlements)
    if not isinstance(required_queries,list) or not required_queries: raise ValueError("required coverage questions required")
    seen={row["query"] for row in report["rows"]}
    return {**report,"missing_questions":sorted(set(required_queries)-seen),"trace_complete":all(row["retrieved_ids"] or row["answer_state"]=="abstain" for row in report["rows"]),
            "limitations":"retrieval evidence is source-bounded and is not autonomous advice"}
