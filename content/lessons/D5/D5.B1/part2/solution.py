import numpy as np
def forecast_folds(actual,model,baseline,lower,upper):
 y=np.asarray(actual,float); m=np.asarray(model,float); b=np.asarray(baseline,float); lo=np.asarray(lower,float); hi=np.asarray(upper,float)
 if y.ndim!=1 or any(x.shape!=y.shape for x in (m,b,lo,hi)) or not len(y) or not all(np.isfinite(x).all() for x in (y,m,b,lo,hi)) or (lo>hi).any(): raise ValueError("invalid forecast evidence")
 model_mae=float(np.mean(np.abs(y-m))); baseline_mae=float(np.mean(np.abs(y-b))); coverage=float(np.mean((y>=lo)&(y<=hi)))
 return {"model_mae":model_mae,"baseline_mae":baseline_mae,"skill":1-model_mae/baseline_mae if baseline_mae>0 else 0.,"coverage":coverage,"mean_width":float(np.mean(hi-lo))}
