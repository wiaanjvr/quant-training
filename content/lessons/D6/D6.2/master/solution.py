import numpy as np

def audit_boosting(loss_by_round, label_quality, baseline_loss):
    loss=np.asarray(loss_by_round,float); quality=np.asarray(label_quality,float)
    if loss.ndim!=1 or quality.shape!=loss.shape or len(loss)<2 or not np.isfinite(loss).all() or not np.isfinite(quality).all() or ((quality<0)|(quality>1)).any() or baseline_loss<0:
        raise ValueError("invalid boosting curve")
    stop=int(np.argmin(loss))+1; ratio=float(quality[stop-1]); decision="use_early_stopped" if loss[stop-1]<baseline_loss and ratio>=.8 else "retain_baseline"
    return {"stop_round":stop,"best_loss":float(loss[stop-1]),"baseline_loss":float(baseline_loss),
            "label_quality_at_stop":ratio,"decision":decision,
            "limitations":"A low held-out loss can still overstate noisy vendor labels; stopping does not turn weak labels into ground truth."}
