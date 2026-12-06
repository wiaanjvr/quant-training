def review_batches(length, batch_size):
    """Concept recall: dl.tensors_autograd."""
    if length<0 or batch_size<1: raise ValueError("length and batch size are invalid")
    sizes=[batch_size]*(length//batch_size)+([length%batch_size] if length%batch_size else [])
    return {"sizes":sizes,"batches":len(sizes),"last":sizes[-1] if sizes else 0}
