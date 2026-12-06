import numpy as np
def volatility_loss(realised,garch_forecast,baseline):
 r=np.asarray(realised,float); f=np.asarray(garch_forecast,float); b=np.asarray(baseline,float)
 if r.shape!=f.shape or f.shape!=b.shape or r.ndim!=1 or not len(r) or not np.isfinite(r).all() or not np.isfinite(f).all() or not np.isfinite(b).all() or (f<=0).any() or (b<=0).any(): raise ValueError("invalid variance evidence")
 q=lambda v: float(np.mean(r/v+np.log(v)))
 gm=q(f); bm=q(b)
 return {"garch_qlike":gm,"baseline_qlike":bm,"improvement":bm-gm,"beats_baseline":gm<bm}
