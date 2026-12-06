import math

def review_chain_gradient(x, weight, target):
    """Concept recall: dl.computational_graph."""
    z=float(x)*float(weight); prediction=1/(1+math.exp(-z)); error=prediction-float(target)
    return {"prediction":prediction,"dz":error,"dw":error*float(x)}
