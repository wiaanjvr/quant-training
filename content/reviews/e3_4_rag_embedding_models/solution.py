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
