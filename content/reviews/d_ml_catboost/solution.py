def review_r_d_ml_catboost(gl, hl, gr, hr, l2=0.0, gamma=0.0):
    """Recall CatBoost: ordered boosting and categorical features with a direct private-wealth example."""
    l=float(l2); g=float(gamma)
    if min(float(hl),float(hr),l,g)<0 or float(hl)+float(hr)+l<=0: raise ValueError("gain")
    return .5*(float(gl)**2/(float(hl)+l)+float(gr)**2/(float(hr)+l)-(float(gl)+float(gr))**2/(float(hl)+float(hr)+l))-g
