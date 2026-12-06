import numpy as np

def stack_features(base_predictions, fold_ids):
 p=np.asarray(base_predictions,float); folds=np.asarray(fold_ids)
 if p.ndim!=3 or folds.shape!=(p.shape[1],) or not np.isfinite(p).all() or p.shape[0]<2: raise ValueError("OOF dimensions invalid")
 seen=[]
 for fold in sorted(set(folds.tolist())):
  seen.append({"fold":fold,"rows":np.flatnonzero(folds==fold).tolist()})
 return {"oof_matrix":p.transpose(1,0,2)[:,:,0].tolist(),"fold_rows":seen}
