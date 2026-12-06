def review_inverse_error_blend(errors, forecasts):
    """Concept recall: ml.regime_aware_models."""
    if len(errors)!=len(forecasts) or not errors or any(e<0 for e in errors): raise ValueError("forecast inputs are invalid")
    inv=[1/(e+1e-12) for e in errors]; w=[x/sum(inv) for x in inv]; return {"weights":w,"forecast":sum(a*b for a,b in zip(w,forecasts)),"models":len(w)}
