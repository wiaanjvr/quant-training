import numpy as np
def review_d_ts_acf_pacf(values, lag):
 y=np.asarray(values,float)-np.mean(values)
 if y.ndim!=1 or not 1<=lag<len(y) or not np.isfinite(y).all() or np.dot(y,y)==0: raise ValueError("invalid autocorrelation")
 return {"acf":float(np.dot(y[lag:],y[:-lag])/np.dot(y,y))}
