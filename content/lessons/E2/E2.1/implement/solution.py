import math
def implement_e2_1(values):
    if not isinstance(values,(list,tuple)) or not values: raise ValueError("values must be a non-empty list")
    clean=[]
    for v in values:
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)): raise ValueError("values must be finite numbers")
        clean.append(float(v))
    return {"count":len(clean),"mean":sum(clean)/len(clean),"minimum":min(clean),"maximum":max(clean)}
