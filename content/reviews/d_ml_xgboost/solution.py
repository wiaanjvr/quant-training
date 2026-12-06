def review_r_d_ml_xgboost(gl, hl, gr, hr, l2=0.0, gamma=0.0):
    """Recall XGBoost: regularised objective and second-order splits with a direct private-wealth example."""
    l=float(l2); g=float(gamma)
    if min(float(hl),float(hr),l,g)<0 or float(hl)+float(hr)+l<=0: raise ValueError("gain")
    return .5*(float(gl)**2/(float(hl)+l)+float(gr)**2/(float(hr)+l)-(float(gl)+float(gr))**2/(float(hl)+float(hr)+l))-g
