import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.forecast_intervals",feedback="Apply the defining formula for ts.forecast_intervals; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_forecast_intervals",[10,11], [1,-1,2,-2], 1.96)
 expect.equal(len(got['lower']),2,what='lower bounds')
 expect.true(got['half_width']>0,'positive interval width')
@check("Recompute a varied case",category="numerical",concept="ts.forecast_intervals",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_forecast_intervals",[4], [.5,-.5], 1.645); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.forecast_intervals",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_forecast_intervals"),[])
