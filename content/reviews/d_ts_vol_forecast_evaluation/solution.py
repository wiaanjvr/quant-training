import numpy as np
def review_d_ts_vol_forecast_evaluation(actual, model, baseline):
 y=np.asarray(actual,float); p=np.asarray(model,float); b=np.asarray(baseline,float)
 if y.shape!=p.shape or y.shape!=b.shape or y.ndim!=1 or not len(y): raise ValueError("aligned forecasts")
 ml=float(np.mean(np.abs(y-p))); bl=float(np.mean(np.abs(y-b)))
 return {"model_mae":ml,"baseline_mae":bl,"skill":1-ml/bl if bl>0 else 0.0}
