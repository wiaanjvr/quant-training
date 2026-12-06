def quality_tier_metrics(labels, predicted_tiers, probabilities):
    """Quality-tier evaluation for the stock classification models project."""
    import math
    if not labels or len(labels)!=len(predicted_tiers) or len(labels)!=len(probabilities): raise ValueError("aligned")
    if any(x<0 or x>1 for x in probabilities): raise ValueError("probability")
    accuracy=sum(a==b for a,b in zip(labels,predicted_tiers))/len(labels); brier=sum((int(a==pred)-p)**2 for a,pred,p in zip(labels,predicted_tiers,probabilities))/len(labels)
    return {"accuracy":accuracy,"brier":round(brier,12),"rare_class_recall":sum(a==0 and p==0 for a,p in zip(labels,predicted_tiers))/sum(a==0 for a in labels) if 0 in labels else 0.}
