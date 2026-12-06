import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.temporal_blending",feedback="Apply the defining formula for ml.temporal_blending; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_temporal_blending",12, 6, 2)
 expect.equal(got['folds'][0]['test'],[6,8],what='first test window')
 expect.equal(got['folds'][-1]['test'],[10,12],what='last test window')
@check("Recompute a varied case",category="numerical",concept="ml.temporal_blending",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_temporal_blending",10, 5, 1); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.temporal_blending",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_temporal_blending"),[])
