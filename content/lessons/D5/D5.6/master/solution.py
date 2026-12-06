import numpy as np

def audit_garch(returns, realised_variance, parameter_grid, initial_variance):
    r=np.asarray(returns,float); realised=np.asarray(realised_variance,float)
    if r.shape!=realised.shape or r.ndim!=1 or not len(r) or not np.isfinite(r).all() or not np.isfinite(realised).all() or not parameter_grid:
        raise ValueError("volatility evidence is invalid")
    rows=[]
    for omega,alpha,beta in parameter_grid:
        if min(omega,alpha,beta,initial_variance)<0 or alpha+beta>=1: raise ValueError("invalid GARCH grid")
        variance=initial_variance; forecasts=[]
        for value in r:
            variance=omega+alpha*value*value+beta*variance; forecasts.append(variance)
        f=np.asarray(forecasts); mask=realised>=0
        loss=float(np.mean(realised[mask]/f[mask]+np.log(f[mask])))
        rows.append({"omega":omega,"alpha":alpha,"beta":beta,"qlike":loss,"forecasts":f.tolist()})
    chosen=min(rows,key=lambda x:x["qlike"]); baseline=float(np.mean(realised/(realised.mean()+1e-18)+np.log(realised.mean()+1e-18)))
    return {"candidates":rows,"selected":{k:chosen[k] for k in ("omega","alpha","beta")},
            "selected_qlike":chosen["qlike"],"baseline_qlike":baseline,
            "limitations":"Variance forecasts are sensitive to tails, jumps and parameter persistence; a QLIKE win is not a loss-probability guarantee."}
