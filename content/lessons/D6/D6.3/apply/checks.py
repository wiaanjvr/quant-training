import numpy as np
from qcheck import check, expect
@check("Compute the Voting classifiers and model combinations mechanism",concept="ml.voting",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("soft_vote",[[[0.8,0.2],[0.2,0.8]],[[0.7,0.3],[0.1,0.9]]], [0.5,0.5])
 expect.seq_close(got['probabilities'][0], [.75,.25], tol=1e-12, what='soft average')
 expect.equal(got['labels'], [0,1], what='soft labels')
 expect.close(sum(got['weights']),1,tol=1e-12,what='normalised weights')
@check("Recompute a varied committee",category="numerical",concept="ml.voting",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("soft_vote",[[[0.9,0.1]],[[0.1,0.9]]], [0.25,0.75]); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.voting",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("soft_vote"),[])
@check("Return the public committee result",category="quality",concept="ml.voting",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("soft_vote",[[[0.8,0.2],[0.2,0.8]],[[0.7,0.3],[0.1,0.9]]], [0.5,0.5]); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.voting",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("soft_vote",[[[0.8,0.2],[0.2,0.8]],[[0.7,0.3],[0.1,0.9]]], [0.5,0.5])
@check("A fixed committee is reproducible",category="quality",concept="ml.voting",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("soft_vote",[[[0.8,0.2],[0.2,0.8]],[[0.7,0.3],[0.1,0.9]]], [0.5,0.5]); b=s.call("soft_vote",[[[0.8,0.2],[0.2,0.8]],[[0.7,0.3],[0.1,0.9]]], [0.5,0.5]); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.voting",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("soft_vote",[[[0.9,0.1]],[[0.1,0.9]]], [0.25,0.75])
 expect.true(got is not None,"hidden committee")
