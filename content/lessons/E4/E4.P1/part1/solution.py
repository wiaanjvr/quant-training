import math


def e4_p1_part1(values):
    if not isinstance(values,(list,tuple)) or not values:
        raise ValueError("values must be a non-empty list")
    clean=[]
    for value in values:
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)):
            raise ValueError("values must be finite numbers")
        clean.append(float(value))
    mean=sum(clean)/len(clean)
    return {"count":len(clean),"mean":mean,"minimum":min(clean),"maximum":max(clean),"baseline_gap":mean-0.70,"limitations":"Historical performance is not proof of future results; costs and changing conditions may alter future outcomes."}
