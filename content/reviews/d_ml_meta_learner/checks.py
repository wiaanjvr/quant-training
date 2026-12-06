import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.meta_learner",feedback="Apply the defining formula for ml.meta_learner; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_meta_learner",[[.1,.3],[.8,.7],[.2,.5]], [0,1,0], .1)
 expect.equal(len(got['weights']),2,what='base weights')
 expect.true(np.isfinite(got['intercept']),'finite intercept')
@check("Recompute a varied case",category="numerical",concept="ml.meta_learner",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_meta_learner",[[.1],[.4],[.9]], [0,0,1], .2); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.meta_learner",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_meta_learner"),[])
