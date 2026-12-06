import numpy as np

def adaboost_update(weights, errors):
    w=np.asarray(weights,float); wrong=np.asarray(errors,bool)
    if w.ndim!=1 or wrong.shape!=w.shape or not len(w) or (w<0).any() or w.sum()<=0 or not np.isfinite(w).all(): raise ValueError("weights and errors are invalid")
    w=w/w.sum(); error=float(np.dot(w,wrong))
    if not 0<error<1: raise ValueError("a weak learner must beat chance but not be perfect")
    alpha=.5*np.log((1-error)/error); updated=w*np.exp(alpha*np.where(wrong,1,-1)); updated/=updated.sum()
    return {"alpha":float(alpha),"updated":updated.tolist(),"weighted_error":error}
