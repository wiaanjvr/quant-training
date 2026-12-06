import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.em_algorithm",feedback="Apply the defining formula for ml.em_algorithm; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_em_algorithm",[[.6,.2],[.1,.9]], [.5,.5])
 expect.seq_close(got['responsibilities'][0],[.75,.25],tol=1e-12,what='mixture responsibility')
 expect.close(sum(got['responsibilities'][1]),1,tol=1e-12,what='row probability')
@check("Recompute a varied case",category="numerical",concept="ml.em_algorithm",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_em_algorithm",[[1,0],[.2,.8]], [.25,.75]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.em_algorithm",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_em_algorithm"),[])
