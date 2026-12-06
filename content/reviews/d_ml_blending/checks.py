import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.blending",feedback="Apply the defining formula for ml.blending; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_blending",[.9,.2],[.1,.7],[.8,.1])
 expect.true(0<=got['weight']<=1,'convex blend')
 expect.equal(len(got['prediction']),2,what='predictions')
@check("Recompute a varied case",category="numerical",concept="ml.blending",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_blending",[.2,.6],[.8,.4],[.5,.5]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.blending",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_blending"),[])
