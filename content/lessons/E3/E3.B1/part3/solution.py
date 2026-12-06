def e3_boss_release(results, relevant_ids, cited_ids, k):
    if not isinstance(results,list) or not isinstance(relevant_ids,list) or not isinstance(cited_ids,list) or not isinstance(k,int) or k<=0 or not relevant_ids: raise ValueError("evaluation lists and positive k required")
    found=set(results[:k])&set(relevant_ids); recall=len(found)/len(relevant_ids)
    rank=next((i for i,item in enumerate(results,1) if item in relevant_ids),None); mrr=0.0 if rank is None else 1/rank
    valid=set(cited_ids)<=set(results[:k]) and bool(cited_ids)
    return {"recall_at_k":recall,"mrr":mrr,"citation_valid":valid,"release":valid and recall>=0.8,
            "answer_state":"answer" if valid else "abstain","limitations":"a pass is corpus and golden-set specific; human research review remains required"}
