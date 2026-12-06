import numpy as np
def review_d_ts_online_detection(values, reference, allowance, threshold):
 y=np.asarray(values,float)
 if y.ndim!=1 or allowance<0 or threshold<=0: raise ValueError("invalid CUSUM")
 c=0.; path=[]; alerts=[]
 for i,v in enumerate(y):
  c=max(0.,c+v-reference-allowance); path.append(c)
  if c>threshold: alerts.append(i)
 return {"path":path,"alerts":alerts}
