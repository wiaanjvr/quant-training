import numpy as np

def fit_blend_weight(first, second, target):
 a=np.asarray(first,float); b=np.asarray(second,float); y=np.asarray(target,float)
 if a.shape!=b.shape or b.shape!=y.shape or y.ndim!=1 or not np.isfinite(a).all() or not np.isfinite(b).all() or not np.isfinite(y).all(): raise ValueError("aligned finite vectors required")
 denominator=float(np.dot(a-b,a-b)); weight= float(np.dot(y-b,a-b)/denominator) if denominator>0 else .5
 weight=min(1,max(0,weight)); prediction=weight*a+(1-weight)*b
 return {"weight":weight,"prediction":prediction.tolist(),"mse":float(np.mean((y-prediction)**2))}
