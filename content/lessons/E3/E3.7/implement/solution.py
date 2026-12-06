def recall_at_k(results, relevant_ids, k):
    if not isinstance(results,list) or not isinstance(relevant_ids,list) or not all(isinstance(x,str) for x in results+relevant_ids):
        raise ValueError("ID lists required")
    if not relevant_ids or len(set(relevant_ids))!=len(relevant_ids) or not isinstance(k,int) or isinstance(k,bool) or k<=0:
        raise ValueError("unique positive relevant set and positive k required")
    found=set(results[:k])&set(relevant_ids)
    return {"recall":len(found)/len(relevant_ids),"found_ids":sorted(found),"relevant_count":len(relevant_ids),"k":k}
