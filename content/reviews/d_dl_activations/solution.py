import math

def review_activation_gradients(z):
    """Concept recall: dl.activations."""
    z=float(z); stable=1/(1+math.exp(-z)) if z>=0 else math.exp(z)/(1+math.exp(z))
    return {"sigmoid":stable,"sigmoid_gradient":stable*(1-stable),"relu_gradient":1.0 if z>0 else 0.0}
