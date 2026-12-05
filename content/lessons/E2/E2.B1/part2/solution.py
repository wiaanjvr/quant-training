import math
def e2_boss_eval(predictions,references,seed):
    if not isinstance(predictions,(list,tuple)) or not isinstance(references,(list,tuple)) or not predictions: raise ValueError("predictions and references must be non-empty lists")
    if len(predictions)!=len(references): raise ValueError("predictions and references must have equal length")
    if isinstance(seed,bool) or not isinstance(seed,int) or seed<=0: raise ValueError("seed must be positive")
    accuracy=sum(p==r for p,r in zip(predictions,references))/len(predictions)
    margin=1.96*math.sqrt(max(0.0,accuracy*(1-accuracy)/len(predictions)))
    return {"count":len(predictions),"accuracy":accuracy,"lower":max(0.0,accuracy-margin),"upper":min(1.0,accuracy+margin),"seed":seed}
