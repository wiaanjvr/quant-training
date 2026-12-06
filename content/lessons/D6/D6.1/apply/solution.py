import numpy as np

def bag_predictions(predictions):
    p=np.asarray(predictions,float)
    if p.ndim!=2 or not p.size or not np.isfinite(p).all(): raise ValueError("predictions must be a finite matrix")
    average=p.mean(axis=0); disagreement=p.var(axis=0,ddof=0).mean()
    return {"prediction":average.tolist(),"mean_model_disagreement":float(disagreement),"models":len(p)}
