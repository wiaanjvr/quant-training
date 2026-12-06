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

def hybrid_fuse(lexical_ids, dense_ids, constant):
    if not isinstance(lexical_ids,list) or not isinstance(dense_ids,list) or not all(isinstance(x,str) for x in lexical_ids+dense_ids) or not isinstance(constant,(int,float)) or isinstance(constant,bool) or constant<0:
        raise ValueError("rank lists and non-negative constant required")
    ids=set(lexical_ids)|set(dense_ids); scores={}
    for item_id in ids:
        scores[item_id]=sum(1/(constant+ranking.index(item_id)+1) for ranking in (lexical_ids,dense_ids) if item_id in ranking)
    return [{"id":item_id,"score":scores[item_id]} for item_id in sorted(ids,key=lambda x:(-scores[x],x))]

def hybrid_pipeline(query, documents, dense_ids, rerank_pool, k):
    if not isinstance(rerank_pool,int) or isinstance(rerank_pool,bool) or rerank_pool<=0: raise ValueError("rerank pool required")
    lexical=[row["id"] for row in bm25_lite(query,documents,rerank_pool)]
    fused=hybrid_fuse(lexical,dense_ids,60)
    return {"candidate_ids":[row["id"] for row in fused[:rerank_pool]],"results":fused[:k],
            "rerank_pool":rerank_pool,"limitations":"reranking cannot recover a document omitted by both candidate searches"}
