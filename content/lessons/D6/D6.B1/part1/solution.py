import numpy as np
def committee_oof(predictions,targets):
 p=np.asarray(predictions,float); y=np.asarray(targets,float)
 if p.ndim!=2 or y.shape!=(len(p),) or not len(p) or not np.isfinite(p).all() or not np.isfinite(y).all() or ((y<0)|(y>1)).any(): raise ValueError("invalid OOF committee")
 equal=p.mean(axis=1); brier=float(np.mean((equal-y)**2)); singles=[float(np.mean((p[:,i]-y)**2)) for i in range(p.shape[1])]
 corr=np.corrcoef(p.T) if p.shape[1]>1 else np.array([[1.]])
 return {"oof_matrix":p.tolist(),"equal_prediction":equal.tolist(),"equal_brier":brier,"single_brier":singles,"mean_error_correlation":float(np.mean(corr[np.triu_indices(len(corr),1)])) if len(corr)>1 else 0.0}
