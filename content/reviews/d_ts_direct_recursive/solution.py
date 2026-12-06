import numpy as np
def review_d_ts_direct_recursive(values, lags):
 y=np.asarray(values,float)
 if y.ndim!=1 or not lags or max(lags)>=len(y) or min(lags)<1: raise ValueError("invalid lags")
 start=max(lags); return {"features":[[float(y[t-k]) for k in lags] for t in range(start,len(y))]}
