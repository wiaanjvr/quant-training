import numpy as np

def hmm_filter(likelihoods, initial, transition):
    obs=np.asarray(likelihoods,float); prior=np.asarray(initial,float); trans=np.asarray(transition,float)
    if obs.ndim!=2 or prior.ndim!=1 or trans.shape!=(len(prior),len(prior)) or obs.shape[1]!=len(prior) or not len(obs):
        raise ValueError("HMM dimensions are invalid")
    if not np.isfinite(obs).all() or not np.isfinite(prior).all() or not np.isfinite(trans).all() or (obs<0).any() or (prior<0).any() or (trans<0).any():
        raise ValueError("likelihoods and probabilities must be non-negative")
    current=prior/prior.sum(); path=[]
    for row in obs:
        current=(current@trans)*row; total=current.sum()
        if total<=0: raise ValueError("an observation has zero model probability")
        current=current/total; path.append(current.tolist())
    return {"posterior":path,"final":path[-1]}
