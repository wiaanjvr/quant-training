def recall_at_k(results, relevant_ids, k):
    if not isinstance(results,list) or not isinstance(relevant_ids,list) or not all(isinstance(x,str) for x in results+relevant_ids):
        raise ValueError("ID lists required")
    if not relevant_ids or len(set(relevant_ids))!=len(relevant_ids) or not isinstance(k,int) or isinstance(k,bool) or k<=0:
        raise ValueError("unique positive relevant set and positive k required")
    found=set(results[:k])&set(relevant_ids)
    return {"recall":len(found)/len(relevant_ids),"found_ids":sorted(found),"relevant_count":len(relevant_ids),"k":k}

def retrieval_metrics(results, relevance):
    from math import log2
    if not isinstance(results,list) or not isinstance(relevance,dict) or not relevance:
        raise ValueError("results and graded relevance required")
    if any(not isinstance(value,(int,float)) or isinstance(value,bool) or value<0 for value in relevance.values()):
        raise ValueError("non-negative gains required")
    k=len(results); found=[item for item in results[:k] if item in relevance and relevance[item]>0]
    recall=len(set(found))/sum(1 for value in relevance.values() if value>0) if any(relevance.values()) else 0.0
    rr=1/next((rank for rank,item in enumerate(results,1) if relevance.get(item,0)>0),float("inf"))
    dcg=sum(relevance.get(item,0)/log2(rank+1) for rank,item in enumerate(results,1))
    ideal=sum(value/log2(rank+1) for rank,value in enumerate(sorted(relevance.values(),reverse=True)[:k],1))
    return {"recall_at_k":recall,"mrr":rr,"ndcg":dcg/ideal if ideal else 0.0,"k":k}

def evaluate_golden_set(cases, k, minimum_recall):
    if not isinstance(cases,list) or not cases or not isinstance(k,int) or k<=0 or not isinstance(minimum_recall,(int,float)) or not 0<=minimum_recall<=1:
        raise ValueError("cases and evaluation thresholds required")
    rows=[]
    for case in cases:
        if not all(field in case for field in ("question","results","relevance","expected_facts","slice")): raise ValueError("complete golden-set row required")
        metrics=retrieval_metrics(case["results"][:k],case["relevance"])
        metrics["expected_fact_count"]=len(case["expected_facts"])
        rows.append({"question":case["question"],"slice":case["slice"],**metrics})
    means={metric:sum(row[metric] for row in rows)/len(rows) for metric in ("recall_at_k","mrr","ndcg")}
    return {"rows":rows,"means":means,"sample_size":len(rows),"k":k,
            "passes":means["recall_at_k"]>=minimum_recall,
            "limitations":"golden-set evidence is sample, corpus and version specific; it does not establish future quality"}
