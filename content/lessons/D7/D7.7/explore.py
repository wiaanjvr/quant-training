def conv1d_valid(values, kernel, stride=1, bias=0.0):
    """Conv1d valid with explicit validation."""
    if not values or not kernel or stride < 1 or len(kernel)>len(values): raise ValueError("values, kernel and stride are invalid")
    out=[]
    for start in range(0,len(values)-len(kernel)+1,stride):
        out.append(sum(float(a)*float(b) for a,b in zip(values[start:start+len(kernel)],kernel))+float(bias))
    return {"output":out,"length":len(out),"receptive_field":len(kernel),"parameters":len(kernel)+1}

example_args = ([1, 2, 3, 4], [1, -1], 1)

print("Demo loaded. The function runs, but no experiment variables have been created.")
