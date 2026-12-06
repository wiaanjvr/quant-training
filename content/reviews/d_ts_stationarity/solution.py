import numpy as np
def review_d_ts_stationarity(values, lag):
 y=np.asarray(values,float)
 if y.ndim!=1 or not 1<=lag<len(y) or not np.isfinite(y).all(): raise ValueError("invalid difference")
 return {"difference":(y[lag:]-y[:-lag]).tolist()}
