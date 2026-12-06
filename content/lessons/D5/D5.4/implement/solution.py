import numpy as np

def simple_smoothing(values, alpha, steps):
    y=np.asarray(values,float)
    if y.ndim != 1 or not len(y) or not np.isfinite(y).all() or not 0 <= alpha <= 1 or not isinstance(steps,int) or steps < 1:
        raise ValueError("invalid smoothing input")
    level=float(y[0])
    for value in y[1:]: level=float(alpha*value+(1-alpha)*level)
    return {"level":level,"forecast":[level]*steps}
