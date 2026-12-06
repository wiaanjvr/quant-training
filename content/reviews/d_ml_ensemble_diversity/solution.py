import numpy as np
def review_d_ml_ensemble_diversity(predictions):
 p=np.asarray(predictions,float)
 if p.ndim!=2 or not p.size: raise ValueError("prediction matrix")
 return {"mean":p.mean(axis=0).tolist(),"disagreement":float(p.var(axis=0).mean())}
