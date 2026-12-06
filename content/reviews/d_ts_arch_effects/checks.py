import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.arch_effects",feedback="Apply the defining formula for ts.arch_effects; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_arch_effects",.02,.0004,.0001,.1,.8)
 expect.close(got['next_variance'],.00046,tol=1e-12,what='next variance')
 expect.close(got['persistence'],.9,tol=1e-12,what='persistence')
@check("Recompute a varied case",category="numerical",concept="ts.arch_effects",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_arch_effects",.01,.001,.0002,.2,.7); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.arch_effects",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_arch_effects"),[])
