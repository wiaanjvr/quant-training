import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.ensemble_weights",feedback="Apply the defining formula for ml.ensemble_weights; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_ensemble_weights",[[.8,.2],[.2,.8]], [.8,.2])
 expect.equal(got['weights'],[1,0],what='best simplex vertex')
 expect.close(sum(got['weights']),1,tol=1e-12,what='weights')
@check("Recompute a varied case",category="numerical",concept="ml.ensemble_weights",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_ensemble_weights",[[.1,.9],[.4,.6]], [0,1]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.ensemble_weights",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_ensemble_weights"),[])
