import numpy as np
def review_d_ml_voting(probabilities, weights):
 p=np.asarray(probabilities,float); w=np.asarray(weights,float)
 if p.ndim!=3 or w.shape!=(len(p),) or (w<0).any() or w.sum()<=0: raise ValueError("invalid vote")
 w=w/w.sum(); out=np.tensordot(w,p,axes=(0,0))
 return {"probabilities":out.tolist(),"labels":np.argmax(out,axis=1).tolist()}
