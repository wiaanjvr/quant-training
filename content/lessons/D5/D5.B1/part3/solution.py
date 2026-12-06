import numpy as np
def forecast_audit_decision(fold_model_mae,fold_baseline_mae,coverage,materiality):
 m=np.asarray(fold_model_mae,float); b=np.asarray(fold_baseline_mae,float)
 if m.shape!=b.shape or m.ndim!=1 or not len(m) or not np.isfinite(m).all() or not np.isfinite(b).all() or (m<0).any() or (b<0).any() or not 0<=coverage<=1 or materiality<0: raise ValueError("invalid forecast audit")
 gain=float(np.mean(b-m)); consistent=int(np.sum(m<b))
 decision="use_model" if gain>=materiality and consistent>=len(m)/2 else ("monitor" if gain>0 else "retain_baseline")
 return {"decision":decision,"mean_gain":gain,"beats_folds":consistent,"coverage":float(coverage),"limitations":"Historical skill and interval coverage are conditional on publication timing, forecast horizon and regime; they are not future profitability."}
