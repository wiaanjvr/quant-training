import numpy as np

def boosted_vote(votes, alphas, labels=None):
    v=np.asarray(votes,float); a=np.asarray(alphas,float)
    if v.ndim!=2 or a.shape!=(v.shape[0],) or not np.isfinite(v).all() or not np.isfinite(a).all(): raise ValueError("votes and alphas must align")
    margin=v.T@a; probability=1/(1+np.exp(-np.asarray(margin)))
    result={"margin":margin.tolist(),"probability":probability.tolist(),"agreement":int(np.sign(v).T.shape[0]) if False else 0}
    if labels is not None:
        y=np.asarray(labels,int)
        if y.shape!=(v.shape[1],): raise ValueError("labels misaligned")
        result["error_rate"]=float(np.mean((margin>=0)!=y))
    return result
