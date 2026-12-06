import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.stationarity",feedback="Apply the defining formula for ts.stationarity; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_stationarity",[1,2,4,7], 1)
 expect.equal(got['difference'],[1,2,3],what='lag difference')
@check("Recompute a varied case",category="numerical",concept="ts.stationarity",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_stationarity",[2,1,4,3], 2); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.stationarity",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_stationarity"),[])
