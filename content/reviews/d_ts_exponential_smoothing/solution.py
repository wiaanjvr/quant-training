import numpy as np
def review_d_ts_exponential_smoothing(values, alpha):
 y=np.asarray(values,float)
 if y.ndim!=1 or not len(y) or not np.isfinite(y).all() or not 0<=alpha<=1: raise ValueError("invalid smoothing")
 level=float(y[0])
 for value in y[1:]: level=alpha*value+(1-alpha)*level
 return {"level":level,"forecast":level}
