def bm25_lite(query, documents, k):
    if not isinstance(query,str) or not query.strip() or not isinstance(documents,dict) or not documents or not isinstance(k,int) or isinstance(k,bool) or k<=0:
        raise ValueError("query, documents and positive k required")
    terms=set(query.lower().split()); rows=[]
    for item_id,text in documents.items():
        if not isinstance(text,str): raise ValueError("document text required")
        words=text.lower().split()
        score=sum(words.count(term) for term in terms)/max(1,len(words))
        rows.append({"id":item_id,"score":score})
    rows.sort(key=lambda row:(-row["score"],row["id"]))
    return rows[:k]
