def filtered_search(records, entitlements, k):
    if not isinstance(records,list) or not records or not isinstance(entitlements,list) or not isinstance(k,int) or isinstance(k,bool) or k<=0:
        raise ValueError("records, entitlements and positive k required")
    allowed=set(entitlements); eligible=[]
    for row in records:
        if not isinstance(row,dict) or not all(key in row for key in ("id","access","score","version")): raise ValueError("index metadata incomplete")
        if row["access"] in allowed: eligible.append(row.copy())
    eligible.sort(key=lambda row:(-float(row["score"]),row["id"]))
    return eligible[:k]
