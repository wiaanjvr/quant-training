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
