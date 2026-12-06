def scaled_dot_attention(query, keys, values):
    from math import exp,sqrt,isfinite
    if not query or not keys or len(keys)!=len(values) or any(len(row)!=len(query) for row in keys):
        raise ValueError("query and keys must be non-empty with matching dimensions")
    try:
        q=[float(x) for x in query]; ks=[[float(x) for x in row] for row in keys]
        vs=[[float(x) for x in row] for row in values]
    except (TypeError,ValueError):
        raise ValueError("numeric tensors required") from None
    width=len(vs[0]) if vs else 0
    if not width or any(len(row)!=width for row in vs) or not all(isfinite(x) for x in q+sum(ks,[])+sum(vs,[])):
        raise ValueError("finite values with equal value width required")
    logits=[sum(a*b for a,b in zip(q,k))/sqrt(len(q)) for k in ks]
    peak=max(logits); exponentials=[exp(x-peak) for x in logits]; denominator=sum(exponentials)
    weights=[x/denominator for x in exponentials]
    return {"weights":weights,"output":[sum(w*row[j] for w,row in zip(weights,vs)) for j in range(width)]}

def interpret_attention_batch(queries, keys, values):
    if not isinstance(queries,list) or not queries:
        raise ValueError("queries must be non-empty")
    rows=[]
    for index,query in enumerate(queries):
        result=scaled_dot_attention(query,keys,values)
        if abs(sum(result["weights"])-1)>1e-12:
            raise ValueError("attention weights must normalise")
        rows.append({"token_index":index,**result})
    return {"tokens":rows,"explanation":"weights are internal diagnostics, not source citations"}
