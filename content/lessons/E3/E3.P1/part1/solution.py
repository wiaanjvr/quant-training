def e3_p1_ingest(records):
    import hashlib
    if not isinstance(records,list) or not records: raise ValueError("records required")
    out={}
    for row in records:
        if not isinstance(row,dict) or not all(k in row for k in ("id","text","date","access")): raise ValueError("source metadata incomplete")
        digest=hashlib.sha256(row["text"].encode()).hexdigest()
        out[(row["id"],digest)]={**row,"hash":digest,"chunk_id":f"{row['id']}:1"}
    return {"chunks":list(out.values()),"duplicate_count":len(records)-len(out),"metadata_required":["id","date","access"]}
