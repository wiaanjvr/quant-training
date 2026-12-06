import numpy as np

def holt_forecast(values, alpha, beta, steps):
    y=np.asarray(values,float)
    if y.ndim != 1 or len(y)<2 or not np.isfinite(y).all() or not 0<=alpha<=1 or not 0<=beta<=1 or steps<1:
        raise ValueError("invalid Holt inputs")
    level=float(y[0]); trend=float(y[1]-y[0])
    for value in y[1:]:
        old=level; level=float(alpha*value+(1-alpha)*(level+trend))
        trend=float(beta*(level-old)+(1-beta)*trend)
    forecast=[float(level+h*trend) for h in range(1,int(steps)+1)]
    return {"level":level,"trend":trend,"forecast":forecast}
