import numpy as np

def direct_ridge_forecast(train, holdout, lag, ridge):
    tr=np.asarray(train,float); te=np.asarray(holdout,float)
    if tr.ndim!=1 or te.ndim!=1 or not np.isfinite(tr).all() or not np.isfinite(te).all() or lag<1 or ridge<0 or len(tr)<=lag or not len(te):
        raise ValueError("invalid feature forecast")
    x=np.array([tr[t-lag:t] for t in range(lag,len(tr))]); y=tr[lag:]
    beta=np.linalg.solve(x.T@x+ridge*np.eye(lag),x.T@y)
    history=tr.tolist(); forecasts=[]
    for _ in range(len(te)):
        value=float(np.dot(beta,np.array(history[-lag:]))); forecasts.append(value); history.append(value)
    mae=float(np.mean(np.abs(te-forecasts))); baseline=float(np.mean(np.abs(te-tr[-1])))
    return {"coefficients":beta.tolist(),"forecast":forecasts,"model_mae":mae,
            "baseline_mae":baseline,"recursive":True}
