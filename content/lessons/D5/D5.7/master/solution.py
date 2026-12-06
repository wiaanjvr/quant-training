import numpy as np

def audit_feature_forecast(train, holdout, lags, ridge):
    tr=np.asarray(train,float); te=np.asarray(holdout,float)
    if tr.ndim!=1 or te.ndim!=1 or not len(tr) or not len(te) or not np.isfinite(tr).all() or not np.isfinite(te).all() or not lags or ridge<0:
        raise ValueError("invalid forecast audit")
    rows=[]
    for lag in sorted(set(lags)):
        if lag<1 or lag>=len(tr): raise ValueError("invalid lag")
        x=np.array([tr[t-lag:t] for t in range(lag,len(tr))]); y=tr[lag:]
        beta=np.linalg.solve(x.T@x+ridge*np.eye(lag),x.T@y)
        history=tr.tolist(); f=[]
        for _ in range(len(te)):
            z=float(np.dot(beta,np.array(history[-lag:]))); f.append(z); history.append(z)
        rows.append({"lag":lag,"forecast":f,"mae":float(np.mean(np.abs(te-f)))})
    best=min(rows,key=lambda r:(r["mae"],r["lag"])); base=float(np.mean(np.abs(te-tr[-1])))
    return {"candidates":rows,"selected_lag":best["lag"],"skill":1-best["mae"]/base if base>0 else 0.0,
            "baseline_mae":base,
            "limitations":"Recursive multi-step errors feed into later lags and a release-vintage feature audit is still required."}
