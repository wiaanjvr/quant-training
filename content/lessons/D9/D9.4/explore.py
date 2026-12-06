import math

def blend_volatility(garch, realised, machine_learning, actual):
    """Blend volatility with explicit validation."""
    cols=[garch,realised,machine_learning]; n=len(actual)
    if not n or any(len(c)!=n for c in cols): raise ValueError("forecast and actual rows must be non-empty and equal")
    errors=[sum((float(p)-float(a))**2 for p,a in zip(c,actual))/n for c in cols]
    inv=[1/(e+1e-12) for e in errors]; weights=[v/sum(inv) for v in inv]
    blended=[sum(w*float(c[i]) for w,c in zip(weights,cols)) for i in range(n)]
    rmse=math.sqrt(sum((p-a)**2 for p,a in zip(blended,actual))/n)
    return {"weights":weights,"blended":blended,"rmse":rmse,"errors":errors}

example_args = ([0.1, 0.2], [0.12, 0.18], [0.11, 0.3], [0.11, 0.19])

print("Demo loaded. The function runs, but no experiment variables have been created.")
