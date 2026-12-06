import numpy as np

def bootstrap_indices(n, rng):
    if not isinstance(n,int) or n<1 or not isinstance(rng,np.random.Generator): raise ValueError("n and rng are invalid")
    return {"indices":rng.integers(0,n,size=n).tolist(),"n":n}
