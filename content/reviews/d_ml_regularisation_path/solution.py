def review_r_d_ml_regularisation_path(x, y, penalty):
    """Recall Regularisation paths and choosing the penalty with a direct private-wealth example."""
    import numpy as np
    X=np.asarray(x,float); b=np.asarray(y,float); p=float(penalty)
    if X.ndim!=2 or len(X)!=len(b) or p<0: raise ValueError("ridge")
    return list(map(float,np.linalg.solve(X.T@X+p*np.eye(X.shape[1]),X.T@b)))
