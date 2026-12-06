def review_affine_neuron(inputs, weights, bias):
    """Concept recall: dl.perceptron."""
    if not inputs or len(inputs)!=len(weights): raise ValueError("vectors must be non-empty and equal")
    z=sum(float(x)*float(w) for x,w in zip(inputs,weights))+float(bias)
    return {"logit":z,"active":max(0.0,z),"prediction":int(z>=0)}
