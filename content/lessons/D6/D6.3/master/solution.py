import numpy as np

def audit_combination(predictions, actual, baseline, costs):
 p=np.asarray(predictions,float); y=np.asarray(actual,float); b=np.asarray(baseline,float)
 if p.ndim!=2 or y.shape!=p.shape[1:] or b.shape!=y.shape or not np.isfinite(p).all() or not np.isfinite(y).all() or not np.isfinite(b).all() or costs<0: raise ValueError("invalid forecasts")
 combined=p.mean(axis=0); model=float(np.mean((combined-y)**2)); base=float(np.mean((b-y)**2)); single=float(min(np.mean((row-y)**2) for row in p))
 return {"combined":combined.tolist(),"ensemble_loss":model,"best_single_loss":single,"baseline_loss":base,
 "decision":"use_combination" if model+costs<min(base,single) else "retain_single",
 "limitations":"Error cancellation depends on held-out diversity; a correlated committee can add only cost."}
