def evaluate_folds(model_scores, baseline_scores):
    """Honest time evaluation for the the leaking model project."""
    import math
    if len(model_scores)!=len(baseline_scores) or len(model_scores)<2: raise ValueError("paired fold scores")
    a=list(map(float,model_scores)); b=list(map(float,baseline_scores))
    if not all(math.isfinite(x) and 0<=x<=1 for x in a+b): raise ValueError("scores")
    gaps=[x-y for x,y in zip(a,b)]; mean=sum(gaps)/len(gaps); sd=math.sqrt(sum((x-mean)**2 for x in gaps)/(len(gaps)-1))
    return {"mean_gap":round(mean,12),"se":round(sd/math.sqrt(len(gaps)),12),"beats_baseline":mean-sd/math.sqrt(len(gaps))>0}
