import numpy as np

def evaluate_volatility(realised_variance, forecast_variance, baseline_variance):
    r=np.asarray(realised_variance,float); f=np.asarray(forecast_variance,float); b=np.asarray(baseline_variance,float)
    if r.ndim!=1 or f.shape!=r.shape or b.shape!=r.shape or not len(r) or not np.isfinite(r).all() or not np.isfinite(f).all() or not np.isfinite(b).all():
        raise ValueError("aligned finite variances are required")
    if (r<0).any() or (f<=0).any() or (b<=0).any(): raise ValueError("variance domains are invalid")
    qlike=lambda v: float(np.mean(r/v+np.log(v)))
    model=qlike(f); base=qlike(b)
    return {"model_qlike":model,"baseline_qlike":base,"improvement":base-model,
            "beats_baseline":model<base}
