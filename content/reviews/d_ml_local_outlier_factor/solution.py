import numpy as np
def review_d_ml_local_outlier_factor(scores, capacity):
 s=np.asarray(scores,float)
 if s.ndim!=1 or not len(s) or not np.isfinite(s).all() or not 1<=capacity<=len(s): raise ValueError("invalid anomaly queue")
 return {"order":np.argsort(-s,kind='stable')[:capacity].tolist(),"scores":np.sort(s)[::-1][:capacity].tolist()}
