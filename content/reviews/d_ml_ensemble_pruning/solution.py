import numpy as np
def review_d_ml_ensemble_pruning(losses, costs, materiality):
 l=np.asarray(losses,float); c=np.asarray(costs,float)
 if l.shape!=c.shape or l.ndim!=1 or materiality<0: raise ValueError("invalid cost evidence")
 utility=l+c*materiality; chosen=int(np.argmin(utility))
 return {"utility":utility.tolist(),"chosen":chosen}
