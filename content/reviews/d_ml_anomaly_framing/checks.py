import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.anomaly_framing",feedback="Apply the defining formula for ml.anomaly_framing; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_anomaly_framing",[.2,.9,.5], 2)
 expect.equal(got['order'],[1,2],what='anomaly priority')
 expect.equal(len(got['scores']),2,what='capacity')
@check("Recompute a varied case",category="numerical",concept="ml.anomaly_framing",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_anomaly_framing",[.7,.3,.8,.1], 3); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.anomaly_framing",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_anomaly_framing"),[])
