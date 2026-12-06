def fit_context(chunks, token_limit, output_reserve):
    if not isinstance(chunks,list) or not chunks or not all(isinstance(x,dict) and isinstance(x.get("id"),str) and isinstance(x.get("tokens"),int) and not isinstance(x.get("tokens"),bool) and x["tokens"]>0 for x in chunks):
        raise ValueError("chunks need unique positive token counts and IDs")
    if len({x["id"] for x in chunks})!=len(chunks):
        raise ValueError("chunk IDs must be unique")
    if not isinstance(token_limit,int) or isinstance(token_limit,bool) or not isinstance(output_reserve,int) or isinstance(output_reserve,bool) or token_limit<=0 or output_reserve<0 or output_reserve>=token_limit:
        raise ValueError("positive limit and reserve below the limit required")
    capacity=token_limit-output_reserve; used=0; fitted=[]; omitted=[]
    for row in chunks:
        if used+row["tokens"]<=capacity:
            fitted.append(row["id"]); used+=row["tokens"]
        else: omitted.append(row["id"])
    return {"included_ids":fitted,"omitted_ids":omitted,"input_tokens":used,
            "headroom":capacity-used,"output_reserve":output_reserve}

def select_context(chunks, token_limit, output_reserve, required_ids):
    if not isinstance(required_ids,list):
        raise ValueError("required_ids must be a list")
    required=set(required_ids)
    ordered=sorted(chunks,key=lambda row:(row["id"] not in required,row.get("relevance",0)*-1,row["id"]))
    report=fit_context(ordered,token_limit,output_reserve)
    return {**report,"required_missing":sorted(required-set(report["included_ids"])),"strategy":"required evidence before optional similarity order"}

def audit_context_window(chunks, token_limit, output_reserve, required_ids):
    selection=select_context(chunks,token_limit,output_reserve,required_ids)
    complete=not selection["required_missing"] and selection["output_reserve"]>0
    return {**selection,"complete":complete,"stateful_memory":False,
            "limitations":"fitting a sequence does not ensure every position is attended to equally"}
