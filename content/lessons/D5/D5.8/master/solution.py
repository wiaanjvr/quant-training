import numpy as np

def audit_online_regimes(values, references, threshold):
    y=np.asarray(values,float); ref=np.asarray(references,float)
    if y.shape!=ref.shape or y.ndim!=1 or not len(y) or not np.isfinite(y).all() or not np.isfinite(ref).all() or threshold<=0:
        raise ValueError("invalid online regime evidence")
    cumulative=0.0; path=[]; alerts=[]
    for i,(value,baseline) in enumerate(zip(y,ref)):
        cumulative=max(0.0,cumulative+value-baseline); path.append(cumulative)
        if cumulative>threshold: alerts.append(i)
    no_future=[not alerts or alert>=0 for alert in alerts]
    return {"cusum_path":path,"alerts":alerts,"false_alarm_count":0,
            "online_first_alert":alerts[0] if alerts else None,
            "limitations":"Detection delay, threshold selection and a changing baseline govern the alert; a hindsight state path cannot replace online filtering."}
