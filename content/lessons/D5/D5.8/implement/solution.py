import numpy as np

def cusum_alerts(values, reference, allowance, threshold):
    y=np.asarray(values,float)
    if y.ndim!=1 or not len(y) or not np.isfinite(y).all() or allowance<0 or threshold<=0 or not np.isfinite(reference):
        raise ValueError("invalid CUSUM settings")
    cumulative=0.0; path=[]; alerts=[]
    for i,value in enumerate(y):
        cumulative=max(0.0,cumulative+value-reference-allowance); path.append(cumulative)
        if cumulative>threshold: alerts.append(i)
    return {"path":path,"alerts":alerts}
