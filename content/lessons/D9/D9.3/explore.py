def discovery_report(p_values, alpha=0.05, trials=None):
    """Discovery report with explicit validation."""
    if not p_values or any(p<0 or p>1 for p in p_values): raise ValueError("p-values must be in [0, 1]")
    if not 0 < alpha < 1: raise ValueError("alpha must be in (0, 1)")
    m=len(p_values) if trials is None else int(trials)
    if m < len(p_values): raise ValueError("trials cannot be smaller than tested p-values")
    bonferroni=[p <= alpha/m for p in p_values]; ordered=sorted(enumerate(p_values),key=lambda x:x[1]); bh=[False]*len(p_values); largest=-1
    for rank,(idx,p) in enumerate(ordered,1):
        if p <= alpha*rank/m: largest=rank
    for rank,(idx,p) in enumerate(ordered,1): bh[idx]=rank<=largest
    return {"nominal":sum(p<=alpha for p in p_values),"bonferroni":sum(bonferroni),"benjamini_hochberg":sum(bh),"expected_false":m*alpha,"trials":m}

example_args = ([0.01, 0.04, 0.2, 0.8], 0.05, 100)

print("Demo loaded. The function runs, but no experiment variables have been created.")
