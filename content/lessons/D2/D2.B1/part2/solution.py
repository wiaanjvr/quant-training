def dividend_alert_metrics(labels, probabilities, baseline_labels, threshold=0.5):
    """Alert metrics for the the dividend-cut early warning project."""
    if not labels or len(labels)!=len(probabilities) or len(labels)!=len(baseline_labels): raise ValueError("aligned vectors")
    y=list(map(int,labels)); p=list(map(float,probabilities)); b=list(map(int,baseline_labels))
    if any(v not in (0,1) for v in y+b) or any(not 0<=v<=1 for v in p): raise ValueError("binary")
    pred=[int(x>=threshold) for x in p]
    def met(q):
        tp=sum(a==1 and z==1 for a,z in zip(y,q)); fp=sum(a==0 and z==1 for a,z in zip(y,q)); fn=sum(a==1 and z==0 for a,z in zip(y,q))
        return 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.
    brier=sum((x-z)**2 for x,z in zip(y,p))/len(y)
    return {"model_f1":met(pred),"baseline_f1":met(b),"brier":round(brier,12)}
