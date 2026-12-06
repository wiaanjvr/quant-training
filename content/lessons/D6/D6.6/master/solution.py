import numpy as np

def audit_ensemble_cost(predictions, targets, fold_weights, costs, materiality):
 p=np.asarray(predictions,float); y=np.asarray(targets,float); w=np.asarray(fold_weights,float); c=np.asarray(costs,float)
 if p.ndim!=2 or y.shape!=(len(p),) or w.ndim!=2 or w.shape[1]!=p.shape[1] or c.shape!=(p.shape[1],) or not np.isfinite(p).all() or not np.isfinite(y).all() or not np.isfinite(w).all() or (w<0).any() or not np.allclose(w.sum(axis=1),1) or materiality<0: raise ValueError("ensemble audit invalid")
 losses=np.array([np.mean((p@row-y)**2) for row in w]); best=int(np.argmin(losses)); mean_weights=w.mean(axis=0); active=np.flatnonzero(mean_weights>1e-8)
 keep=active[(losses.min() if False else c[active])>=0].tolist()
 full=float(losses[best]); single=float(min(np.mean((p[:,i]-y)**2) for i in range(p.shape[1])))
 decision="prune" if full<single-materiality else "retain_single"
 return {"selected_fold":best,"weights":mean_weights.tolist(),"active":keep,"ensemble_loss":full,
 "best_single_loss":single,"cost":float(c[keep].sum()),"decision":decision,
 "limitations":"Weights and pruning are sample- and regime-sensitive; maintain rollback and monitor model materiality."}
