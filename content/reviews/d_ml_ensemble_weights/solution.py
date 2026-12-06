import numpy as np
def review_d_ml_ensemble_weights(predictions, targets):
 p=np.asarray(predictions,float); y=np.asarray(targets,float)
 if p.ndim!=2 or y.shape!=(len(p),) or not p.shape[1]: raise ValueError("prediction grid")
 candidates=np.eye(p.shape[1]); losses=np.array([np.mean((p@w-y)**2) for w in candidates]); i=int(np.argmin(losses))
 return {"weights":candidates[i].tolist(),"loss":float(losses[i])}
