import numpy as np

def prune_ensemble(losses, costs, tolerance):
 loss=np.asarray(losses,float); cost=np.asarray(costs,float)
 if loss.ndim!=1 or cost.shape!=loss.shape or not len(loss) or not np.isfinite(loss).all() or not np.isfinite(cost).all() or (loss<0).any() or (cost<0).any() or tolerance<0: raise ValueError("pruning evidence invalid")
 best=int(np.argmin(loss)); keep=[i for i,value in enumerate(loss) if value<=loss[best]+tolerance or cost[i]==0]
 if not keep: keep=[best]
 return {"keep":keep,"best":best,"retained_cost":float(cost[keep].sum()),"pruned":sorted(set(range(len(loss)))-set(keep))}
