import numpy as np
def review_d_ml_em_algorithm(likelihoods, weights):
 a=np.asarray(likelihoods,float); w=np.asarray(weights,float)
 if a.ndim!=2 or w.ndim!=1 or a.shape[1]!=len(w) or (a<0).any() or (w<=0).any(): raise ValueError("invalid mixture")
 r=a*w; total=r.sum(axis=1)
 if (total<=0).any(): raise ValueError("zero mixture mass")
 return {"responsibilities":(r/total[:,None]).tolist()}
