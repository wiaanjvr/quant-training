def review_r_d_ml_complexity_control(train, validation):
    """Recall Choosing complexity by validation with a direct private-wealth example."""
    if len(train)<2 or len(train)!=len(validation): raise ValueError("curves")
    t=list(map(float,train)); v=list(map(float,validation)); gap=v[-1]-t[-1]
    if t[-1]>.15 and gap<.04: return "underfitting"
    return "overfitting" if gap>.05 and t[-1]<t[0] else "balanced"
