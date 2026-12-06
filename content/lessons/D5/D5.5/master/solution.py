import numpy as np

def audit_arima_grid(train, holdout, orders, max_forecast):
    tr=np.asarray(train,float); te=np.asarray(holdout,float)
    if tr.ndim!=1 or te.ndim!=1 or len(tr)<5 or not len(te) or not np.isfinite(tr).all() or not np.isfinite(te).all() or not orders:
        raise ValueError("invalid ARIMA audit")
    rows=[]
    for p in orders:
        if not isinstance(p,int) or not 1<=p<len(tr)-1: raise ValueError("invalid order")
        x=np.array([tr[p-i-1:len(tr)-i-1] for i in range(p)]).T; beta=np.linalg.lstsq(x,tr[p:],rcond=None)[0]
        history=tr.tolist(); forecasts=[]
        for _ in range(min(max_forecast,len(te))):
            value=float(np.dot(beta,history[-p:][::-1])); forecasts.append(value); history.append(value)
        mae=float(np.mean(np.abs(te[:len(forecasts)]-forecasts)))
        rows.append({"p":p,"forecast":forecasts,"mae":mae})
    chosen=min(rows,key=lambda r:(r["mae"],r["p"]))
    baseline=float(np.mean(np.abs(te-tr[-1])))
    return {"candidates":rows,"selected_p":chosen["p"],"selected_mae":chosen["mae"],"baseline_mae":baseline,
            "limitations":"The compact AR grid and residual fit are historical evidence; a structural break or CPI revision can change the process."}
