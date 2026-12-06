import numpy as np

def fit_meta_learner(oof, targets, ridge):
 z=np.asarray(oof,float); y=np.asarray(targets,float)
 if z.ndim!=2 or y.shape!=(len(z),) or not len(z) or not np.isfinite(z).all() or not np.isfinite(y).all() or ridge<0: raise ValueError("meta evidence invalid")
 design=np.column_stack((np.ones(len(z)),z)); penalty=ridge*np.eye(design.shape[1]); penalty[0,0]=0
 coef=np.linalg.solve(design.T@design+penalty,design.T@y)
 fitted=design@coef
 return {"intercept":float(coef[0]),"weights":coef[1:].tolist(),"fitted":fitted.tolist(),"loss":float(np.mean((y-fitted)**2))}
