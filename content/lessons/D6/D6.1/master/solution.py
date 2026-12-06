import numpy as np

def audit_bagging(predictions, labels, baseline, costs):
    p=np.asarray(predictions,float); y=np.asarray(labels,float); b=np.asarray(baseline,float)
    if p.ndim!=2 or y.shape!=p.shape[1:] or b.shape!=y.shape or not len(p) or not np.isfinite(p).all() or not np.isfinite(y).all() or not np.isfinite(b).all() or costs<0:
        raise ValueError("invalid bagging evidence")
    ensemble=p.mean(axis=0); ensemble_loss=float(np.mean((ensemble-y)**2)); baseline_loss=float(np.mean((b-y)**2))
    individual=float(np.mean([np.mean((row-y)**2) for row in p])); decision="use_bag" if ensemble_loss+costs<baseline_loss and ensemble_loss<individual else "retain_baseline"
    return {"ensemble_prediction":ensemble.tolist(),"ensemble_loss":ensemble_loss,"baseline_loss":baseline_loss,
            "mean_single_loss":individual,"costs":float(costs),"decision":decision,
            "limitations":"A variance reduction is conditional on diverse errors, dated validation and stable labels; it is not future profitability."}
