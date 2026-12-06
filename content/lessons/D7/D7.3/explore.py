import math

def neuron_backward(inputs, target, weights, bias):
    """Neuron backward with explicit validation."""
    if not inputs or len(inputs) != len(weights):
        raise ValueError("inputs and weights must be non-empty and equal length")
    z = sum(float(x)*float(w) for x,w in zip(inputs,weights))+float(bias)
    if z >= 0: prob=1/(1+math.exp(-z))
    else:
        ez=math.exp(z); prob=ez/(1+ez)
    y=float(target)
    if y not in (0.0,1.0): raise ValueError("target must be 0 or 1")
    loss=-(y*math.log(max(prob,1e-15))+(1-y)*math.log(max(1-prob,1e-15)))
    dz=prob-y
    return {"probability":prob,"loss":loss,"grad_weights":[dz*float(x) for x in inputs],"grad_bias":dz}

example_args = ([0.8, 0.3], 1, [0.4, -0.2], 0.1)

print("Demo loaded. The function runs, but no experiment variables have been created.")
