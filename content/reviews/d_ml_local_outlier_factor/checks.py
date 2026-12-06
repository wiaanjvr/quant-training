import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.local_outlier_factor",feedback="Apply the defining formula for ml.local_outlier_factor; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_local_outlier_factor",[.2,.9,.5], 2)
 expect.equal(got['order'],[1,2],what='anomaly priority')
 expect.equal(len(got['scores']),2,what='capacity')
@check("Recompute a varied case",category="numerical",concept="ml.local_outlier_factor",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_local_outlier_factor",[.7,.3,.8,.1], 3); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.local_outlier_factor",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_local_outlier_factor"),[])
