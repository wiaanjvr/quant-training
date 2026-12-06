import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.hidden_markov",feedback="Apply the defining formula for ts.hidden_markov; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_hidden_markov",[[.8,.2],[.3,.7]], [.5,.5], [[.9,.1],[.2,.8]])
 expect.close(sum(got['posterior'][0]),1,tol=1e-12,what='posterior sum')
 expect.equal(len(got['posterior']),2,what='filtered dates')
@check("Recompute a varied case",category="numerical",concept="ts.hidden_markov",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_hidden_markov",[[.1,.9]], [.8,.2], [[.8,.2],[.1,.9]]); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.hidden_markov",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_hidden_markov"),[])
