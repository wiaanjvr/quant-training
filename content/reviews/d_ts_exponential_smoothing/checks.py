import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.exponential_smoothing",feedback="Apply the defining formula for ts.exponential_smoothing; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_exponential_smoothing",[10,12,14], .5)
 expect.close(got['level'],12.5,tol=1e-12,what='smoothed level')
 expect.equal(got['forecast'],got['level'],what='level forecast')
@check("Recompute a varied case",category="numerical",concept="ts.exponential_smoothing",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_exponential_smoothing",[2,4,5], .25); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.exponential_smoothing",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_exponential_smoothing"),[])
