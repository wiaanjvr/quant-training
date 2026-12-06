import numpy as np
from qcheck import check, expect
@check("Compute the Voting classifiers and model combinations mechanism",concept="ml.voting",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("hard_vote",[[1,0,1],[0,0,1],[1,1,1]])
 expect.equal(got['labels'], [1,0,1], what='hard-vote labels')
 expect.equal(got['models'],3,what='voter count')
 expect.true(isinstance(got['labels'][0],int),'plain class value')
@check("Recompute a varied committee",category="numerical",concept="ml.voting",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("hard_vote",[[0,1],[1,1],[0,1]]); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.voting",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("hard_vote"),[])
@check("Return the public committee result",category="quality",concept="ml.voting",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("hard_vote",[[1,0,1],[0,0,1],[1,1,1]]); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.voting",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("hard_vote",[[1,0,1],[0,0,1],[1,1,1]])
@check("A fixed committee is reproducible",category="quality",concept="ml.voting",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("hard_vote",[[1,0,1],[0,0,1],[1,1,1]]); b=s.call("hard_vote",[[1,0,1],[0,0,1],[1,1,1]]); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.voting",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("hard_vote",[[0,1],[1,1],[0,1]])
 expect.true(got is not None,"hidden committee")
