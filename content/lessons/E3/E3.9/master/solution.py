def decompose_query(companies, metric, period, access):
    if not isinstance(companies,list) or not companies or any(not isinstance(x,str) or not x for x in companies) or len(set(companies))!=len(companies):
        raise ValueError("unique companies required")
    if not all(isinstance(x,str) and x for x in (metric,period,access)): raise ValueError("metric, period and access required")
    queries=[{"company":company,"query":f"{company} {metric} {period}","period":period,"access":access} for company in companies]
    return {"queries":queries,"rounds":1,"max_hops":2}

def as_of_filter(records, companies, as_of, entitlements):
    if not isinstance(records,list) or not isinstance(companies,list) or not companies or not isinstance(as_of,int) or not isinstance(entitlements,list):
        raise ValueError("records, companies, year and entitlements required")
    company_set=set(companies); allowed=set(entitlements); rows=[]
    for row in records:
        if not isinstance(row,dict) or not all(k in row for k in ("company","year","status","access")): raise ValueError("temporal metadata incomplete")
        if row["company"] in company_set and row["year"]<=as_of and row["status"]=="active" and row["access"] in allowed: rows.append(row.copy())
    return rows

def multi_hop_compare(companies, metric, period, as_of, records, entitlements):
    plan=decompose_query(companies,metric,period,entitlements[0] if entitlements else "")
    rows=as_of_filter(records,companies,as_of,entitlements)
    covered={row["company"] for row in rows}; missing=sorted(set(companies)-covered)
    return {**plan,"retrieved":rows,"missing_companies":missing,"answer_state":"answer" if not missing else "abstain",
            "limitations":"each retrieval hop can omit or distort evidence; all constraints must be replayed"}
