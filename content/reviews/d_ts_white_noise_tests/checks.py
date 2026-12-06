import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.white_noise_tests",feedback="Apply the defining formula for ts.white_noise_tests; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_white_noise_tests",[1,2,3,4,5], 1)
 expect.close(got['acf'],.4,tol=1e-12,what='lag autocorrelation')
@check("Recompute a varied case",category="numerical",concept="ts.white_noise_tests",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_white_noise_tests",[0,1,0,1], 1); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.white_noise_tests",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_white_noise_tests"),[])
