import numpy as np

def audit_smoothing(values, holdout, alphas):
    train=np.asarray(values,float); test=np.asarray(holdout,float)
    if train.ndim!=1 or test.ndim!=1 or not len(train) or not len(test) or not np.isfinite(train).all() or not np.isfinite(test).all() or not alphas:
        raise ValueError("invalid smoothing evaluation")
    candidates=[]
    for alpha in alphas:
        if not 0<=alpha<=1: raise ValueError("alpha is invalid")
        level=float(train[0])
        for value in train[1:]: level=alpha*value+(1-alpha)*level
        pred=np.repeat(level,len(test)); residual=test-pred
        candidates.append({"alpha":float(alpha),"forecast":pred.tolist(),"mae":float(np.mean(np.abs(residual))),
                           "interval_width":float(1.96*np.std(residual,ddof=1)) if len(test)>1 else 0.0})
    best=min(candidates,key=lambda x:(x["mae"],x["alpha"]))
    baseline=float(np.mean(np.abs(test-train[-1])))
    return {"candidates":candidates,"selected_alpha":best["alpha"],"baseline_mae":baseline,
            "selected_mae":best["mae"],
            "limitations":"A residual interval assumes future shocks resemble the short holdout and cannot capture a new client event."}
