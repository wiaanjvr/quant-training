import numpy as np
def review_d_ml_kmeans(points, centres):
 x=np.asarray(points,float); c=np.asarray(centres,float)
 if x.ndim!=2 or c.ndim!=2 or x.shape[1]!=c.shape[1] or not np.isfinite(x).all() or not np.isfinite(c).all(): raise ValueError("invalid geometry")
 d=((x[:,None]-c[None])**2).sum(axis=2); labels=np.argmin(d,axis=1)
 return {"labels":labels.tolist(),"inertia":float(d[np.arange(len(x)),labels].sum())}
