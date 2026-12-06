import numpy as np
def review_d_ml_blending(first, second, target):
 a=np.asarray(first,float); b=np.asarray(second,float); y=np.asarray(target,float)
 if a.shape!=b.shape or b.shape!=y.shape or y.ndim!=1: raise ValueError("aligned blend")
 d=a-b; w=float(np.dot(y-b,d)/np.dot(d,d)) if np.dot(d,d)>0 else .5; w=min(1,max(0,w))
 return {"weight":w,"prediction":(w*a+(1-w)*b).tolist()}
