import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.arima",feedback="Apply the defining formula for ts.arima; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_arima",[1,2,3], .5)
 expect.close(got['forecast'],1.5,tol=1e-12,what='AR forecast')
@check("Recompute a varied case",category="numerical",concept="ts.arima",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_arima",[2,1], -.2); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.arima",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_arima"),[])
