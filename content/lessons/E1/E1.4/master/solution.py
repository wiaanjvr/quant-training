def cosine(left, right):
    if not isinstance(left,list) or not isinstance(right,list) or len(left)!=len(right) or not left:
        raise ValueError("matching non-empty vectors required")
    try:
        from math import isfinite, sqrt
        a=[float(v) for v in left]; b=[float(v) for v in right]
    except (TypeError,ValueError):
        raise ValueError("numeric vectors required") from None
    if not all(isfinite(v) for v in a+b) or not any(a) or not any(b):
        raise ValueError("finite non-zero vectors required")
    return sum(x*y for x,y in zip(a,b))/sqrt(sum(x*x for x in a)*sum(y*y for y in b))

def semantic_rank(query, documents):
    if not isinstance(documents,list) or not documents:
        raise ValueError("documents must be non-empty")
    rows=[]
    seen=set()
    for row in documents:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or row["id"] in seen:
            raise ValueError("unique document IDs required")
        seen.add(row["id"])
        rows.append({"id":row["id"],"score":cosine(query,row.get("embedding")),"access":row.get("access","research")})
    rows.sort(key=lambda row:(-row["score"],row["id"]))
    return rows

def permissioned_semantic_search(query, documents, entitlements, k):
    if not isinstance(entitlements,list) or not isinstance(k,int) or isinstance(k,bool) or k <= 0:
        raise ValueError("entitlements and positive k required")
    allowed=set(entitlements)
    visible=[row for row in documents if row.get("access") in allowed]
    ranked=semantic_rank(query,visible)
    return {"results":ranked[:k],"visible_count":len(visible),
            "limitation":"similarity is a rank signal and does not verify negation, recency or truth"}
