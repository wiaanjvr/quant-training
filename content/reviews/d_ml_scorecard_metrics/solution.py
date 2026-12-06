def review_cost_threshold(probabilities, labels, threshold, missed_cost):
    """Concept recall: ml.scorecard_metrics."""
    if not probabilities or len(probabilities)!=len(labels): raise ValueError("score inputs are invalid")
    pred=[p>=threshold for p in probabilities]; fn=sum(not a and b for a,b in zip(pred,labels)); fp=sum(a and not b for a,b in zip(pred,labels)); return {"false_negative":fn,"false_positive":fp,"cost":fn*missed_cost+fp,"alerts":sum(pred)}
