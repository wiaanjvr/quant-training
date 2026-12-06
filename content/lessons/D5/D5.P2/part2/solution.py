import numpy as np
def online_change_alerts(values,references,allowance,threshold):
 y=np.asarray(values,float); r=np.asarray(references,float)
 if y.shape!=r.shape or y.ndim!=1 or not len(y) or not np.isfinite(y).all() or not np.isfinite(r).all() or allowance<0 or threshold<=0: raise ValueError("invalid online evidence")
 path=[]; c=0.; alerts=[]
 for i,(value,reference) in enumerate(zip(y,r)):
  c=max(0.,c+value-reference-allowance); path.append(c)
  if c>threshold: alerts.append(i)
 return {"path":path,"alerts":alerts,"first_alert":alerts[0] if alerts else None}
