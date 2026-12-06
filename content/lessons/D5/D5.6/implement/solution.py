import numpy as np

def garch_variances(returns, omega, alpha, beta, initial_variance):
    r=np.asarray(returns,float)
    if r.ndim!=1 or not len(r) or not np.isfinite(r).all():
        raise ValueError("returns must be a finite vector")
    if min(omega,alpha,beta,initial_variance)<0 or alpha+beta>=1:
        raise ValueError("GARCH parameters must define positive stationary variance")
    variance=initial_variance; result=[float(variance)]
    for value in r:
        variance=omega+alpha*value*value+beta*variance
        result.append(float(variance))
    return {"variances":result,"next_variance":result[-1]}
