def review_regularised_loss(residuals, weights, penalty=0.1):
    """Concept recall: dl.weight_decay_early_stopping."""
    if not residuals: raise ValueError("residuals must not be empty")
    data=sum(float(r)*float(r) for r in residuals)/len(residuals); reg=float(penalty)*sum(float(w)*float(w) for w in weights)
    return {"data_loss":data,"regularisation":reg,"total":data+reg}
