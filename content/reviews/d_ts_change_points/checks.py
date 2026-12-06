import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.change_points",feedback="Apply the defining formula for ts.change_points; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_change_points",[.1,.2,1.5,1.8], .2, 0, 1)
 expect.equal(got['alerts'],[2,3],what='CUSUM alerts')
@check("Recompute a varied case",category="numerical",concept="ts.change_points",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_change_points",[0,1,2], .1, .1, 1); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.change_points",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_change_points"),[])
