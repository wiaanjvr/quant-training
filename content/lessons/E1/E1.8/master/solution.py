import math
def master_e1_8(candidate,baseline,seed):
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(float(v)) or not 0<=v<=1 for v in (candidate,baseline)): raise ValueError("scores must be in [0, 1]")
    if isinstance(seed,bool) or not isinstance(seed,int) or seed<0: raise ValueError("seed must be a non-negative integer")
    difference=float(candidate)-float(baseline)
    return {"candidate":float(candidate),"baseline":float(baseline),"difference":difference,"beats_baseline":difference>0,"seed":seed,"limitations":"Historical evidence is not proof of future performance or client suitability."}
