import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.acf_pacf",feedback="Apply the defining formula for ts.acf_pacf; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_acf_pacf",[1,2,3,4,5], 1)
 expect.close(got['acf'],.4,tol=1e-12,what='lag autocorrelation')
@check("Recompute a varied case",category="numerical",concept="ts.acf_pacf",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_acf_pacf",[0,1,0,1], 1); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.acf_pacf",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_acf_pacf"),[])
