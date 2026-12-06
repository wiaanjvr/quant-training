import numpy as np
def review_d_ml_dbscan(points, eps, minimum):
 x=np.asarray(points,float)
 if x.ndim!=2 or not len(x) or not np.isfinite(x).all() or eps<=0 or minimum<1: raise ValueError("invalid density")
 n=(np.linalg.norm(x[:,None]-x[None,:],axis=2)<=eps).sum(axis=1)
 return {"core":(n>=minimum).tolist(),"neighbour_counts":n.tolist()}
