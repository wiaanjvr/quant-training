import numpy as np
def review_d_ml_embedding_caveats(original, embedded, k):
 a=np.asarray(original,float); b=np.asarray(embedded,float)
 if a.shape!=b.shape or a.ndim!=2 or not 1<=k<len(a): raise ValueError("invalid embedding")
 def near(x):
  d=np.linalg.norm(x[:,None]-x[None,:],axis=2); np.fill_diagonal(d,np.inf); return np.argsort(d)[:,:k]
 aa,bb=near(a),near(b); score=np.mean([len(set(x).intersection(y))/k for x,y in zip(aa,bb)])
 return {"overlap":float(score)}
