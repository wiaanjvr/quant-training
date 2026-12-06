import numpy as np

def audit_temporal_model(values, predictions, baseline, train, test):
    y=np.asarray(values,float); p=np.asarray(predictions,float); b=np.asarray(baseline,float)
    if y.shape != p.shape or y.shape != b.shape or y.ndim != 1 or len(y) < train+test:
        raise ValueError("aligned series and valid dimensions are required")
    if train < 2 or test < 1 or not np.isfinite(y).all() or not np.isfinite(p).all() or not np.isfinite(b).all():
        raise ValueError("invalid temporal evidence")
    rows=[]
    for start in range(0, len(y)-train-test+1, test):
        block=slice(start+train,start+train+test)
        pm=float(np.mean(np.abs(y[block]-p[block]))); bm=float(np.mean(np.abs(y[block]-b[block])))
        rows.append({"train":[start,start+train],"test":[block.start,block.stop],"model_mae":pm,"baseline_mae":bm})
    mean_skill=1.0-np.mean([r["model_mae"] for r in rows])/np.mean([r["baseline_mae"] for r in rows]) if any(r["baseline_mae"] for r in rows) else 0.0
    return {"folds":rows,"skill":float(mean_skill),"beats_baseline":mean_skill>0,
            "limitations":"Historical walk-forward skill is conditional on publication timing, revisions and regime change; it is not future profitability."}
