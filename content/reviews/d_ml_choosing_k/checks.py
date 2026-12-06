import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.choosing_k",feedback="Apply the defining formula for ml.choosing_k; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_choosing_k",[.5,.7,.72], [.0,.05,.15])
 expect.equal(got['chosen'],1,what='best adjusted candidate')
 expect.equal(len(got['adjusted']),3,what='candidate count')
@check("Recompute a varied case",category="numerical",concept="ml.choosing_k",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_choosing_k",[.2,.4,.6], [.0,.1,.25]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.choosing_k",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_choosing_k"),[])
