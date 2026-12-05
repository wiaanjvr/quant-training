import math
def apply_e1_4(candidate,baseline):
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)) or not 0<=v<=1 for v in (candidate,baseline)): raise ValueError("scores must be in [0, 1]")
    difference=float(candidate)-float(baseline)
    return {"candidate":float(candidate),"baseline":float(baseline),"difference":difference,"beats_baseline":difference>0}
