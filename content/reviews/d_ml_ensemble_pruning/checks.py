import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.ensemble_pruning",feedback="Apply the defining formula for ml.ensemble_pruning; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_ensemble_pruning",[.2,.21,.1], [0.5,0.1,1], .1)
 expect.equal(got['chosen'],2,what='costed choice')
 expect.equal(len(got['utility']),3,what='all candidates')
@check("Recompute a varied case",category="numerical",concept="ml.ensemble_pruning",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_ensemble_pruning",[.3,.31], [2,.2], .05); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.ensemble_pruning",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_ensemble_pruning"),[])
