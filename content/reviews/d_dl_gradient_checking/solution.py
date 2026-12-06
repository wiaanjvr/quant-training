import math

def review_chain_gradient(x, weight, target):
    """Concept recall: dl.gradient_checking."""
    z=float(x)*float(weight); prediction=1/(1+math.exp(-z)); error=prediction-float(target)
    return {"prediction":prediction,"dz":error,"dw":error*float(x)}
