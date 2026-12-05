import math


def model_card_e4_8(candidate,baseline,seed):
    for value in (candidate,baseline):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(float(value)) or not 0 <= value <= 1:
            raise ValueError("candidate and baseline must be finite scores from 0 to 1")
    if isinstance(seed,bool) or not isinstance(seed,int) or seed <= 0:
        raise ValueError("seed must be a positive integer")
    difference=float(candidate)-float(baseline)
    return {"candidate":float(candidate),"baseline":float(baseline),"difference":difference,"beats_baseline":difference>1e-12,"seed":seed,"limitations":"A historical score is not proof of future performance; costs, implementation uncertainty and changing conditions remain."}
