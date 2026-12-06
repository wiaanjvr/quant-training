def chunk_document(document_id, source_date, access, sections, max_tokens):
    if not isinstance(document_id,str) or not document_id or not isinstance(source_date,str) or not isinstance(access,str):
        raise ValueError("document metadata required")
    if not isinstance(sections,list) or not sections or not isinstance(max_tokens,int) or isinstance(max_tokens,bool) or max_tokens<=0:
        raise ValueError("sections and positive chunk limit required")
    chunks=[]; active=[]; used=0
    for section in sections:
        if not isinstance(section,dict) or not isinstance(section.get("text"),str) or not isinstance(section.get("tokens"),int) or section["tokens"]<=0:
            raise ValueError("sections need text and positive tokens")
        if used+section["tokens"]>max_tokens and active:
            chunks.append({"id":f"{document_id}:{len(chunks)+1}","header":f"{document_id}|{source_date}|{access}",
                           "text":" ".join(active),"tokens":used})
            active=[]; used=0
        if section["tokens"]>max_tokens: raise ValueError("section exceeds maximum; use structural or table split")
        active.append(section["text"]); used+=section["tokens"]
    if active: chunks.append({"id":f"{document_id}:{len(chunks)+1}","header":f"{document_id}|{source_date}|{access}","text":" ".join(active),"tokens":used})
    return chunks

def build_table_chunks(document_id, source_date, columns, rows):
    if not isinstance(columns,list) or not columns or not isinstance(rows,list) or not rows: raise ValueError("columns and rows required")
    if any(not isinstance(row,list) or len(row)!=len(columns) for row in rows): raise ValueError("every row must match columns")
    out=[]
    for index,row in enumerate(rows,1):
        text="; ".join(f"{column}={value}" for column,value in zip(columns,row))
        out.append({"id":f"{document_id}:table:{index}","header":f"{document_id}|{source_date}","text":text,"tokens":len(text.split())})
    return out
