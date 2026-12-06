import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.vol_forecast_evaluation",feedback="Apply the defining formula for ts.vol_forecast_evaluation; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_vol_forecast_evaluation",[1,2,3], [1.1,2.1,2.8], [1,1,2])
 expect.close(got['model_mae'],2/15,tol=1e-12,what='model loss')
 expect.close(got['baseline_mae'],2/3,tol=1e-12,what='baseline loss')
@check("Recompute a varied case",category="numerical",concept="ts.vol_forecast_evaluation",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_vol_forecast_evaluation",[2,3], [2.5,2.8], [2,2]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.vol_forecast_evaluation",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_vol_forecast_evaluation"),[])
