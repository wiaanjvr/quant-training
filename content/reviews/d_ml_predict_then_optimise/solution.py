def review_inverse_variance_weights(variances):
    """Concept recall: ml.predict_then_optimise."""
    if len(variances)!=2 or any(v<=0 for v in variances): raise ValueError("two positive variances are required")
    inv=[1/v for v in variances]; w=[x/sum(inv) for x in inv]; return {"weights":w,"concentration":max(w)}
