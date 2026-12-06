import numpy as np

def soft_vote(probabilities, weights):
 p=np.asarray(probabilities,float); w=np.asarray(weights,float)
 if p.ndim!=3 or w.shape!=(p.shape[0],) or (p<0).any() or not np.allclose(p.sum(axis=2),1) or (w<0).any() or w.sum()<=0: raise ValueError("probabilities and weights invalid")
 w=w/w.sum(); combined=np.tensordot(w,p,axes=(0,0))
 return {"probabilities":combined.tolist(),"labels":np.argmax(combined,axis=1).tolist(),"weights":w.tolist()}
