import math

def single_head_attention(queries, keys, values):
    """Single head attention with explicit validation."""
    if not queries or len(queries)!=len(keys) or len(keys)!=len(values): raise ValueError("queries, keys and values must be non-empty and equal length")
    width=len(values[0])
    if any(len(row)!=width for row in values) or any(len(q)!=len(k) for q,k in zip(queries,keys)):
        raise ValueError("vector dimensions are incompatible")
    d=math.sqrt(len(queries[0])); out=[]; weights_all=[]
    for q in queries:
        scores=[sum(float(a)*float(b) for a,b in zip(q,k))/d for k in keys]
        m=max(scores); ex=[math.exp(s-m) for s in scores]; weights=[v/sum(ex) for v in ex]
        out.append([sum(w*float(row[j]) for w,row in zip(weights,values)) for j in range(width)])
        weights_all.append(weights)
    return {"output":out,"weights":weights_all,"row_sums":[sum(r) for r in weights_all],"width":width}

example_args = ([[1, 0], [0, 1]], [[1, 0], [0, 1]], [[2, 0], [0, 4]])

print("Demo loaded. The function runs, but no experiment variables have been created.")
