import numpy as np
def review_d_ml_linear_autoencoder_pca(rows, components):
 x=np.asarray(rows,float)
 if x.ndim!=2 or not np.isfinite(x).all() or not 1<=components<=min(x.shape): raise ValueError("invalid PCA")
 mean=x.mean(axis=0); _,_,vt=np.linalg.svd(x-mean,full_matrices=False); load=vt[:components]
 rebuilt=((x-mean)@load.T)@load+mean
 return {"reconstruction":rebuilt.tolist(),"mse":float(np.mean((x-rebuilt)**2))}
