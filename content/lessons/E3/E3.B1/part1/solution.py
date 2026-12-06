def e3_boss_ingest_chunks(records, max_tokens):
    if not isinstance(records,list) or not records or not isinstance(max_tokens,int) or max_tokens<=0: raise ValueError("records and positive size required")
    chunks=[]
    for row in records:
        if not all(k in row for k in ("id","text","date","access")): raise ValueError("metadata incomplete")
        words=row["text"].split()
        for start in range(0,len(words),max_tokens):
            chunks.append({"id":f"{row['id']}:{len(chunks)+1}","text":" ".join(words[start:start+max_tokens]),
                           "date":row["date"],"access":row["access"]})
    return chunks
