import numpy as np
def review_d_ml_cluster_validation(scores, penalties):
 s=np.asarray(scores,float); p=np.asarray(penalties,float)
 if s.shape!=p.shape or s.ndim!=1 or not len(s) or not np.isfinite(s).all() or not np.isfinite(p).all(): raise ValueError("aligned scores")
 adjusted=s-p; chosen=int(np.argmax(adjusted))
 return {"adjusted":adjusted.tolist(),"chosen":chosen}
