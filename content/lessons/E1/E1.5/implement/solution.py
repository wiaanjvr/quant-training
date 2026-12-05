import math
def implement_e1_5(scores):
    if not isinstance(scores,(list,tuple)) or not scores: raise ValueError("scores must be a non-empty list")
    peak=max(scores); ex=[math.exp(float(v)-peak) for v in scores]; total=sum(ex)
    weights=[v/total for v in ex]
    return {"weights":weights,"sum":sum(weights)}
