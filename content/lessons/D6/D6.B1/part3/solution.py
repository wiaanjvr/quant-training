import numpy as np
def committee_decision(test_predictions,test_targets,weights,costs,materiality):
 p=np.asarray(test_predictions,float); y=np.asarray(test_targets,float); w=np.asarray(weights,float); c=np.asarray(costs,float)
 if p.ndim!=2 or y.shape!=(len(p),) or w.shape!=(p.shape[1],) or c.shape!=w.shape or not np.isfinite(p).all() or not np.isfinite(y).all() or not np.isfinite(w).all() or (w<0).any() or not np.isclose(w.sum(),1) or materiality<0 or (c<0).any(): raise ValueError("invalid locked committee")
 ensemble=float(np.mean((p@w-y)**2)); equal=float(np.mean((p.mean(axis=1)-y)**2)); single=float(min(np.mean((p[:,i]-y)**2) for i in range(p.shape[1])))
 decision="use_committee" if ensemble+float(np.dot(c,w))<min(equal,single)-materiality else "retain_single"
 return {"ensemble_loss":ensemble,"equal_loss":equal,"best_single_loss":single,"cost":float(np.dot(c,w)),"decision":decision,"limitations":"Locked improvement is conditional on stable labels, independent prediction errors and a costed research workflow."}
