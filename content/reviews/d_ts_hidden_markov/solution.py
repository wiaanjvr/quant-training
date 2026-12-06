import numpy as np
def review_d_ts_hidden_markov(likelihoods, initial, transition):
 l=np.asarray(likelihoods,float); p=np.asarray(initial,float); t=np.asarray(transition,float)
 if l.ndim!=2 or l.shape[1]!=len(p) or t.shape!=(len(p),len(p)) or (l<0).any(): raise ValueError("invalid HMM")
 p=p/p.sum(); path=[]
 for row in l:
  p=(p@t)*row; p=p/p.sum(); path.append(p.tolist())
 return {"posterior":path}
