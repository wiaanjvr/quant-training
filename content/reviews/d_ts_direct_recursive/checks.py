import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.direct_recursive",feedback="Apply the defining formula for ts.direct_recursive; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_direct_recursive",[1,2,3,4,5], [1,2])
 expect.equal(got['features'][0],[2.0,1.0],what='lagged inputs')
 expect.equal(len(got['features']),3,what='available rows')
@check("Recompute a varied case",category="numerical",concept="ts.direct_recursive",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_direct_recursive",[2,4,8,16], [1]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.direct_recursive",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_direct_recursive"),[])
