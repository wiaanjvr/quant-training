import numpy as np

def blend_two(first, second, weight):
 a=np.asarray(first,float); b=np.asarray(second,float)
 if a.shape!=b.shape or a.ndim!=1 or not np.isfinite(a).all() or not np.isfinite(b).all() or not 0<=weight<=1: raise ValueError("blend inputs invalid")
 return {"prediction":(weight*a+(1-weight)*b).tolist(),"weight":float(weight)}
