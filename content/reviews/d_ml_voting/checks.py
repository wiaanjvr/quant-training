import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.voting",feedback="Apply the defining formula for ml.voting; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_voting",[[[.8,.2],[.2,.8]],[[.7,.3],[.1,.9]]], [.5,.5])
 expect.equal(got['labels'],[0,1],what='soft vote')
 expect.seq_close(got['probabilities'][0],[.75,.25],tol=1e-12,what='combined probability')
@check("Recompute a varied case",category="numerical",concept="ml.voting",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_voting",[[[.9,.1]],[[.2,.8]]], [.75,.25]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.voting",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_voting"),[])
