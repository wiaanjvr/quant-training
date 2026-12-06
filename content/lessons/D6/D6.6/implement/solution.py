import numpy as np

def convex_weights(predictions, targets):
 p=np.asarray(predictions,float); y=np.asarray(targets,float)
 if p.ndim!=2 or y.shape!=(p.shape[0],) or not p.shape[1] or not np.isfinite(p).all() or not np.isfinite(y).all(): raise ValueError("convex prediction grid invalid")
 m=p.shape[1]; best=(float('inf'),None)
 for i in range(m):
  w=np.zeros(m); w[i]=1; loss=float(np.mean((p@w-y)**2));
  if loss<best[0]: best=(loss,w)
 for i in range(m):
  for j in range(i+1,m):
   d=p[:,i]-p[:,j]; weight=float(np.dot(y-p[:,j],d)/np.dot(d,d)) if np.dot(d,d)>0 else .5
   weight=min(1,max(0,weight)); w=np.zeros(m); w[i]=weight; w[j]=1-weight
   loss=float(np.mean((p@w-y)**2))
   if loss<best[0]: best=(loss,w)
 return {"weights":best[1].tolist(),"loss":best[0]}
