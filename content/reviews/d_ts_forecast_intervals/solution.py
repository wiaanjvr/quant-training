import numpy as np
def review_d_ts_forecast_intervals(forecast, residuals, z):
 f=np.asarray(forecast,float); r=np.asarray(residuals,float)
 if f.ndim!=1 or r.ndim!=1 or len(r)<2 or not np.isfinite(f).all() or not np.isfinite(r).all() or z<=0: raise ValueError("invalid interval")
 width=z*float(np.std(r,ddof=1)); return {"lower":(f-width).tolist(),"upper":(f+width).tolist(),"half_width":width}
