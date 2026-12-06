def ingest_record(source_id, content, source_date, access, parser_version):
    from hashlib import sha256
    values=(source_id,content,source_date,access,parser_version)
    if any(not isinstance(x,str) or not x.strip() for x in values): raise ValueError("all source fields required")
    if not any(ch.isdigit() for ch in source_date) or source_date.count("-")!=2: raise ValueError("source_date must be YYYY-MM-DD shaped")
    fingerprint=sha256(content.encode()).hexdigest()
    return {"source_id":source_id,"content":content,"source_date":source_date,"access":access,
            "parser_version":parser_version,"content_hash":fingerprint,"status":"ready"}

def idempotent_ingest(records):
    if not isinstance(records,list) or not records: raise ValueError("records required")
    unique={}; order=[]
    for row in records:
        record=ingest_record(row.get("source_id"),row.get("content"),row.get("source_date"),row.get("access"),row.get("parser_version"))
        key=(record["source_id"],record["content_hash"],record["parser_version"])
        if key not in unique: unique[key]=record; order.append(key)
    return {"records":[unique[key] for key in order],"duplicate_count":len(records)-len(order)}

def plan_reindex(existing, incoming, parser_version):
    if not isinstance(existing,list) or not isinstance(incoming,list) or not incoming: raise ValueError("existing and incoming records required")
    new=idempotent_ingest(incoming)
    existing_hashes={(row.get("source_id"),row.get("content_hash")) for row in existing}
    inserts=[row for row in new["records"] if (row["source_id"],row["content_hash"]) not in existing_hashes]
    return {"insert":inserts,"delete_count":len(existing)-len(existing_hashes),"duplicate_count":new["duplicate_count"],
            "parser_version":parser_version,"limitations":"OCR or table errors remain subject to parser quality review"}
