import numpy as np
def fit_committee(predictions,targets):
 p=np.asarray(predictions,float); y=np.asarray(targets,float)
 if p.ndim!=2 or y.shape!=(len(p),) or not len(p) or not p.shape[1] or not np.isfinite(p).all() or not np.isfinite(y).all(): raise ValueError("invalid committee fit")
 m=p.shape[1]; candidates=np.eye(m)
 for i in range(m):
  for j in range(i+1,m):
   d=p[:,i]-p[:,j]; w=float(np.dot(y-p[:,j],d)/np.dot(d,d)) if np.dot(d,d)>0 else .5
   row=np.zeros(m); row[i]=min(1,max(0,w)); row[j]=1-row[i]; candidates=np.vstack((candidates,row))
 best=min(candidates,key=lambda w:float(np.mean((p@w-y)**2)))
 return {"weights":best.tolist(),"blend_loss":float(np.mean((p@best-y)**2)),"equal_loss":float(np.mean((p.mean(axis=1)-y)**2))}
