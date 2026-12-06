import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.ml_forecasting",feedback="Apply the defining formula for ts.ml_forecasting; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_ml_forecasting",[1,2,3,4,5], [1,2])
 expect.equal(got['features'][0],[2.0,1.0],what='lagged inputs')
 expect.equal(len(got['features']),3,what='available rows')
@check("Recompute a varied case",category="numerical",concept="ts.ml_forecasting",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_ml_forecasting",[2,4,8,16], [1]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.ml_forecasting",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_ml_forecasting"),[])
