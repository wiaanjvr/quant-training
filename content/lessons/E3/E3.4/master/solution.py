def exact_vector_search(query, vectors, k):
    from math import isfinite,sqrt
    if not isinstance(query,list) or not query or not isinstance(vectors,dict) or not vectors or not isinstance(k,int) or isinstance(k,bool) or k<=0:
        raise ValueError("query, vectors and positive k required")
    q=[float(x) for x in query]; ranked=[]
    qn=sum(x*x for x in q)
    if not qn or not all(isfinite(x) for x in q): raise ValueError("finite non-zero query required")
    for item_id,row in vectors.items():
        if not isinstance(row,list) or len(row)!=len(q): raise ValueError("matching dimensions required")
        values=[float(x) for x in row]; norm=sum(x*x for x in values)
        if not norm or not all(isfinite(x) for x in values): raise ValueError("finite non-zero vectors required")
        ranked.append({"id":item_id,"score":sum(a*b for a,b in zip(q,values))/sqrt(qn*norm)})
    ranked.sort(key=lambda row:(-row["score"],row["id"]))
    return ranked[:k]

def compare_exact_and_ann(query, vectors, ann_ids, k):
    if not isinstance(ann_ids,list): raise ValueError("ANN IDs required")
    exact=exact_vector_search(query,vectors,k); hits=set(row["id"] for row in exact)&set(ann_ids[:k])
    recall=len(hits)/len(exact) if exact else 0.0
    return {"exact":exact,"ann_ids":ann_ids[:k],"recall_at_k":recall,"k":k}

def approve_vector_index(query, vectors, ann_ids, k, min_recall):
    if not isinstance(min_recall,(int,float)) or isinstance(min_recall,bool) or not 0<=min_recall<=1: raise ValueError("recall target required")
    report=compare_exact_and_ann(query,vectors,ann_ids,k)
    return {**report,"minimum_recall":min_recall,"approved":report["recall_at_k"]>=min_recall,
            "limitations":"ANN recall is corpus, query and parameter specific; similarity does not verify truth"}
