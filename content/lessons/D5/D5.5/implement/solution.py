import numpy as np

def ar_forecast(values, p, horizon):
    y=np.asarray(values,float)
    if y.ndim!=1 or len(y)<=p or not np.isfinite(y).all() or not isinstance(p,int) or p<1 or not isinstance(horizon,int) or horizon<1:
        raise ValueError("invalid AR specification")
    design=np.array([y[p-i-1:len(y)-i-1] for i in range(p)]).T
    target=y[p:]
    beta=np.linalg.lstsq(design,target,rcond=None)[0]
    history=y.tolist(); forecasts=[]
    for _ in range(horizon):
        next_value=float(np.dot(beta,history[-p:][::-1]))
        forecasts.append(next_value); history.append(next_value)
    return {"coefficients":beta.tolist(),"forecast":forecasts}
