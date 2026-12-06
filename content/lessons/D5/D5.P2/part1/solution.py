import numpy as np
def filter_regimes(likelihoods,initial,transition):
 l=np.asarray(likelihoods,float); p=np.asarray(initial,float); t=np.asarray(transition,float)
 if l.ndim!=2 or p.ndim!=1 or t.shape!=(len(p),len(p)) or l.shape[1]!=len(p) or (l<0).any() or (p<0).any() or (t<0).any(): raise ValueError("invalid HMM")
 p=p/p.sum(); path=[]
 for row in l:
  p=(p@t)*row
  if p.sum()<=0: raise ValueError("zero probability")
  p=p/p.sum(); path.append(p.tolist())
 return {"posterior":path,"final":path[-1]}
