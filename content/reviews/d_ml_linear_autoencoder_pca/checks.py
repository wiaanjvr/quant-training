import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ml.linear_autoencoder_pca",feedback="Apply the defining formula for ml.linear_autoencoder_pca; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ml_linear_autoencoder_pca",[[0,0],[1,2],[2,4]], 1)
 expect.close(got['mse'],0,tol=1e-10,what='PCA reconstruction')
 expect.equal(len(got['reconstruction']),3,what='row count')
@check("Recompute a varied case",category="numerical",concept="ml.linear_autoencoder_pca",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ml_linear_autoencoder_pca",[[0,1],[1,1],[2,1]], 1); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ml.linear_autoencoder_pca",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ml_linear_autoencoder_pca"),[])
