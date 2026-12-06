def volatility_sequence_windows(values, window, horizon=1):
    """Integrated boss assessment: Implementation."""
    n=len(values)
    if window<1 or horizon<1 or n < window+horizon: raise ValueError("window and horizon must leave complete samples")
    x=[]; y=[]
    for i in range(window,n-horizon+1): x.append([float(v) for v in values[i-window:i]]); y.append(float(values[i+horizon-1]))
    return {"features":x,"targets":y,"rows":len(x),"last_target_index":n-1,"chronological":True}
