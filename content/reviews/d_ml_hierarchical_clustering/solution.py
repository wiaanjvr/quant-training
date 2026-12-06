import math, numpy as np
def review_d_ml_hierarchical_clustering(correlations):
 c=np.asarray(correlations,float)
 if c.ndim!=2 or c.shape[0]!=c.shape[1] or ((c<-1)|(c>1)).any() or not np.isfinite(c).all(): raise ValueError("invalid correlations")
 return {"distances":np.sqrt(np.clip(2*(1-c),0,None)).tolist()}
