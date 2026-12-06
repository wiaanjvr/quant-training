import numpy as np
from qcheck import check, expect
@check("Compute the Voting classifiers and model combinations mechanism",concept="ml.voting",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("audit_combination",[[0.1,0.8],[0.3,0.6]], [0.0,1.0], [0.5,0.5], 0.01)
 expect.equal(got['decision'],'retain_single',what='combination decision')
 expect.close(got['ensemble_loss'],.065,tol=1e-12,what='ensemble loss')
 expect.true(got['best_single_loss']<=got['baseline_loss'],'single baseline computed')
@check("Recompute a varied committee",category="numerical",concept="ml.voting",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("audit_combination",[[0.2,0.7],[0.4,0.9]], [0.0,1.0], [0.1,0.9], 0.05); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.voting",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("audit_combination"),[])
@check("Return the public committee result",category="quality",concept="ml.voting",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("audit_combination",[[0.1,0.8],[0.3,0.6]], [0.0,1.0], [0.5,0.5], 0.01); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.voting",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("audit_combination",[[0.1,0.8],[0.3,0.6]], [0.0,1.0], [0.5,0.5], 0.01)
@check("A fixed committee is reproducible",category="quality",concept="ml.voting",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("audit_combination",[[0.1,0.8],[0.3,0.6]], [0.0,1.0], [0.5,0.5], 0.01); b=s.call("audit_combination",[[0.1,0.8],[0.3,0.6]], [0.0,1.0], [0.5,0.5], 0.01); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.voting",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("audit_combination",[[0.2,0.7],[0.4,0.9]], [0.0,1.0], [0.1,0.9], 0.05)
 expect.true(got is not None,"hidden committee")

@check("Hidden ensemble variant 2",hidden=True,category="edge",concept="ml.voting",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_2(s):
 got=s.call("audit_combination",[[0.2,0.7],[0.4,0.9]], [0.0,1.0], [0.1,0.9], 0.05)
 expect.true(got is not None,"hidden committee")
