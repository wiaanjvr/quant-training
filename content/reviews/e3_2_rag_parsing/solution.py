def ingest_record(source_id, content, source_date, access, parser_version):
    from hashlib import sha256
    values=(source_id,content,source_date,access,parser_version)
    if any(not isinstance(x,str) or not x.strip() for x in values): raise ValueError("all source fields required")
    if not any(ch.isdigit() for ch in source_date) or source_date.count("-")!=2: raise ValueError("source_date must be YYYY-MM-DD shaped")
    fingerprint=sha256(content.encode()).hexdigest()
    return {"source_id":source_id,"content":content,"source_date":source_date,"access":access,
            "parser_version":parser_version,"content_hash":fingerprint,"status":"ready"}
