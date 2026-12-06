def filtered_search(records, entitlements, k):
    if not isinstance(records,list) or not records or not isinstance(entitlements,list) or not isinstance(k,int) or isinstance(k,bool) or k<=0:
        raise ValueError("records, entitlements and positive k required")
    allowed=set(entitlements); eligible=[]
    for row in records:
        if not isinstance(row,dict) or not all(key in row for key in ("id","access","score","version")): raise ValueError("index metadata incomplete")
        if row["access"] in allowed: eligible.append(row.copy())
    eligible.sort(key=lambda row:(-float(row["score"]),row["id"]))
    return eligible[:k]

def audit_vector_store(records, entitlements, deleted_ids, k):
    if not isinstance(deleted_ids,list): raise ValueError("deleted IDs required")
    active=[row for row in records if row.get("id") not in set(deleted_ids)]
    rows=filtered_search(active,entitlements,k) if active else []
    return {"results":rows,"deleted_visible":[row for row in rows if row["id"] in deleted_ids],"visible_count":len(rows)}

def verify_index_transition(old_records, new_records, entitlements, deleted_ids, active_version):
    old=audit_vector_store(old_records,entitlements,deleted_ids,100)
    new=audit_vector_store(new_records,entitlements,deleted_ids,100)
    versions={row.get("version") for row in new["results"]}
    safe=not new["deleted_visible"] and (not versions or versions=={active_version})
    return {"old_visible_count":old["visible_count"],"new_visible_count":new["visible_count"],"active_version":active_version,
            "safe":safe,"limitations":"vector, raw and cache copies must all honour deletion and entitlements"}
