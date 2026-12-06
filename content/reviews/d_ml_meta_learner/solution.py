import numpy as np
def review_d_ml_meta_learner(oof, targets, ridge):
 z=np.asarray(oof,float); y=np.asarray(targets,float)
 if z.ndim!=2 or y.shape!=(len(z),) or ridge<0: raise ValueError("invalid OOF matrix")
 a=np.c_[np.ones(len(z)),z]; coef=np.linalg.solve(a.T@a+ridge*np.eye(a.shape[1]),a.T@y)
 return {"weights":coef[1:].tolist(),"intercept":float(coef[0])}
