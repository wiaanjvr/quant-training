def review_convolution(values, kernel):
    """Concept recall: dl.cnn_architectures."""
    if not values or not kernel or len(kernel)>len(values): raise ValueError("valid convolution inputs are required")
    out=[sum(float(a)*float(b) for a,b in zip(values[i:i+len(kernel)],kernel)) for i in range(len(values)-len(kernel)+1)]
    return {"output":out,"length":len(out),"shared_parameters":len(kernel)}
