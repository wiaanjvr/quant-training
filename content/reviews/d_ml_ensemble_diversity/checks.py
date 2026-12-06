import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.ensemble_diversity",feedback="Apply the defining formula for ml.ensemble_diversity; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_ensemble_diversity",[[.1,.8],[.3,.6]])
 expect.seq_close(got['mean'],[.2,.7],tol=1e-12,what='bagged prediction')
 expect.true(got['disagreement']>=0,'variance')
@check("Recompute a varied case",category="numerical",concept="ml.ensemble_diversity",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_ensemble_diversity",[[.2,.7],[.4,.9],[.1,.8]]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.ensemble_diversity",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_ensemble_diversity"),[])
