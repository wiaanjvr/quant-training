import numpy as np

def seasonal_arima_features(values, seasonal_period, p):
    y=np.asarray(values,float)
    if y.ndim!=1 or len(y)<=seasonal_period+p or not np.isfinite(y).all() or seasonal_period<2 or p<1:
        raise ValueError("invalid seasonal ARIMA input")
    transformed=y[seasonal_period:]-y[:-seasonal_period]
    rows=[]; targets=[]
    for t in range(p,len(transformed)):
        rows.append(list(transformed[t-p:t][::-1])+[y[t+seasonal_period-seasonal_period]])
        targets.append(transformed[t])
    a=np.asarray(rows); beta=np.linalg.lstsq(a,np.asarray(targets),rcond=None)[0]
    fitted=a@beta
    return {"transformed":transformed.tolist(),"coefficients":beta.tolist(),
            "residuals":(np.asarray(targets)-fitted).tolist()}
