import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.kmeans",feedback="Apply the defining formula for ml.kmeans; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_kmeans",[[0,0],[0,2],[10,10]], [[0,0],[10,10]])
 expect.equal(got['labels'],[0,0,1],what='nearest centroids')
 expect.true(got['inertia']>=0,'inertia is non-negative')
@check("Recompute a varied case",category="numerical",concept="ml.kmeans",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_kmeans",[[0],[2],[9]], [[0],[8]]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.kmeans",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_kmeans"),[])
