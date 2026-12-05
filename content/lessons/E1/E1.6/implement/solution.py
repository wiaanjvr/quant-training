import math
def implement_e1_6(logits,temperature):
    if not isinstance(logits,(list,tuple)) or not logits: raise ValueError("logits must be a non-empty list")
    if isinstance(temperature,bool) or not isinstance(temperature,(int,float)) or temperature<=0: raise ValueError("positive temperature required")
    scaled=[float(v)/temperature for v in logits]; peak=max(scaled); ex=[math.exp(v-peak) for v in scaled]; total=sum(ex)
    return {"probabilities":[v/total for v in ex],"temperature":float(temperature)}
