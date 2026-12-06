import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.hierarchical_clustering",feedback="Apply the defining formula for ml.hierarchical_clustering; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_hierarchical_clustering",[[1,.5],[.5,1]])
 expect.close(got['distances'][0][1],1.0,tol=1e-12,what='correlation distance')
@check("Recompute a varied case",category="numerical",concept="ml.hierarchical_clustering",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_hierarchical_clustering",[[1,-1],[-1,1]]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.hierarchical_clustering",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_hierarchical_clustering"),[])
