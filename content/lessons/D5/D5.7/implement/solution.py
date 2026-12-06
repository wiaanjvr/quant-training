import numpy as np

def lag_matrix(values, lags):
    y=np.asarray(values,float)
    if y.ndim!=1 or not np.isfinite(y).all() or not lags or min(lags)<1 or max(lags)>=len(y):
        raise ValueError("invalid lag specification")
    if len(set(lags))!=len(lags): raise ValueError("lags must be unique")
    start=max(lags); rows=[[y[t-lag] for lag in lags] for t in range(start,len(y))]
    return {"features":rows,"targets":y[start:].tolist(),"start":start}
