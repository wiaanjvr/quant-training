import numpy as np
def review_d_ts_ar_ma_processes(values, coefficient):
 y=np.asarray(values,float)
 if y.ndim!=1 or not len(y) or not np.isfinite(y).all(): raise ValueError("invalid AR history")
 return {"forecast":float(coefficient*y[-1])}
