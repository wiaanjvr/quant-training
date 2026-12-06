def decompose_query(companies, metric, period, access):
    if not isinstance(companies,list) or not companies or any(not isinstance(x,str) or not x for x in companies) or len(set(companies))!=len(companies):
        raise ValueError("unique companies required")
    if not all(isinstance(x,str) and x for x in (metric,period,access)): raise ValueError("metric, period and access required")
    queries=[{"company":company,"query":f"{company} {metric} {period}","period":period,"access":access} for company in companies]
    return {"queries":queries,"rounds":1,"max_hops":2}
