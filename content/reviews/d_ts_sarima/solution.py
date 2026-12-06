import numpy as np
def review_d_ts_sarima(values, coefficient):
 y=np.asarray(values,float)
 if y.ndim!=1 or not len(y) or not np.isfinite(y).all(): raise ValueError("invalid AR history")
 return {"forecast":float(coefficient*y[-1])}
