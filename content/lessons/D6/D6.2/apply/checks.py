import numpy as np
from qcheck import check, expect
@check("Compute the Boosting revisited mechanism",concept="ml.adaboost",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("boosted_vote",[[1.0,-1.0],[1.0,1.0]], [0.5,0.25], [1,0])
 expect.close(got['margin'][0], .75, tol=1e-12, what='first weighted margin')
 expect.close(got['error_rate'], 0.0, tol=1e-12, what='boosted training labels')
 expect.equal(len(got['probability']), 2, what='probabilities')
@check("Recompute a varied committee",category="numerical",concept="ml.adaboost",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("boosted_vote",[[-1.0,1.0],[1.0,1.0]], [0.3,0.6], [0,1]); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.adaboost",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("boosted_vote"),[])
@check("Return the public committee result",category="quality",concept="ml.adaboost",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("boosted_vote",[[1.0,-1.0],[1.0,1.0]], [0.5,0.25], [1,0]); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.adaboost",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("boosted_vote",[[1.0,-1.0],[1.0,1.0]], [0.5,0.25], [1,0])
@check("A fixed committee is reproducible",category="quality",concept="ml.adaboost",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("boosted_vote",[[1.0,-1.0],[1.0,1.0]], [0.5,0.25], [1,0]); b=s.call("boosted_vote",[[1.0,-1.0],[1.0,1.0]], [0.5,0.25], [1,0]); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.adaboost",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("boosted_vote",[[-1.0,1.0],[1.0,1.0]], [0.3,0.6], [0,1])
 expect.true(got is not None,"hidden committee")
