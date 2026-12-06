def review_r_d_ml_normal_equations(x, y):
    """Recall Least squares via the normal equations with a direct private-wealth example."""
    import numpy as np
    a=np.asarray(x,float); b=np.asarray(y,float)
    if a.ndim!=1 or len(a)!=len(b) or len(a)<2 or np.ptp(a)==0: raise ValueError("regression")
    X=np.column_stack([np.ones(len(a)),a]); c=np.linalg.lstsq(X,b,rcond=None)[0]; return list(map(float,c))
