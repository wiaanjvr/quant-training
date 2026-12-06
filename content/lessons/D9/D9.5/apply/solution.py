def credit_threshold(probabilities, defaults, false_alarm_cost=1.0, missed_cost=10.0, threshold=0.5):
    """Credit threshold with explicit validation."""
    if not probabilities or len(probabilities)!=len(defaults): raise ValueError("probabilities and defaults must be non-empty and equal")
    if any(p<0 or p>1 for p in probabilities) or any(y not in (0,1) for y in defaults): raise ValueError("probabilities or labels are invalid")
    pred=[int(p>=threshold) for p in probabilities]; tp=sum(a==1 and y==1 for a,y in zip(pred,defaults)); fp=sum(a==1 and y==0 for a,y in zip(pred,defaults)); fn=sum(a==0 and y==1 for a,y in zip(pred,defaults)); tn=len(pred)-tp-fp-fn
    return {"true_positive":tp,"false_positive":fp,"false_negative":fn,"true_negative":tn,"cost":float(false_alarm_cost)*fp+float(missed_cost)*fn,"precision":tp/(tp+fp) if tp+fp else 0.0}
