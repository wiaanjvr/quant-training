import math


def analyze_e3_1(values):
    if not isinstance(values,(list,tuple)) or not values:
        raise ValueError("values must be a non-empty list")
    clean=[]
    for value in values:
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)):
            raise ValueError("values must be finite numbers")
        clean.append(float(value))
    return {"count":len(clean),"mean":sum(clean)/len(clean),"minimum":min(clean),"maximum":max(clean),"reviewed":True}
