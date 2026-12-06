import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.embedding_caveats",feedback="Apply the defining formula for ml.embedding_caveats; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_embedding_caveats",[[0,0],[0,1],[10,10],[11,10]], [[0,0],[0,2],[10,10],[11,11]], 1)
 expect.true(0<=got['overlap']<=1,'overlap is bounded')
 expect.close(got['overlap'],1,tol=1e-12,what='nearest-neighbour overlap')
@check("Recompute a varied case",category="numerical",concept="ml.embedding_caveats",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_embedding_caveats",[[0],[1],[10],[11]], [[0],[2],[10],[12]], 2); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.embedding_caveats",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_embedding_caveats"),[])
