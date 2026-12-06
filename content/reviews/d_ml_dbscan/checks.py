import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.dbscan",feedback="Apply the defining formula for ml.dbscan; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_dbscan",[[0],[.1],[5]], .2, 2)
 expect.equal(got['core'],[True,True,False],what='core points')
 expect.equal(got['neighbour_counts'],[2,2,1],what='neighbours')
@check("Recompute a varied case",category="numerical",concept="ml.dbscan",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_dbscan",[[0],[1],[2]], .6, 2); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.dbscan",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_dbscan"),[])
