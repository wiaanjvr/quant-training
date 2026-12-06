import numpy as np
from qcheck import check, expect
@check("Compute the Ensemble optimisation mechanism",concept="ml.ensemble_weights",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("prune_ensemble",[0.2,0.21,0.5], [1.0,0.5,3.0], 0.02)
 expect.equal(got['keep'],[0,1],what='loss-equivalent candidates')
 expect.equal(got['best'],0,what='best raw loss')
 expect.close(got['retained_cost'],1.5,tol=1e-12,what='retained cost')
@check("Recompute a varied committee",category="numerical",concept="ml.ensemble_weights",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("prune_ensemble",[0.1,0.4], [2.0,1.0], 0.0); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.ensemble_weights",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("prune_ensemble"),[])
@check("Return the public committee result",category="quality",concept="ml.ensemble_weights",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("prune_ensemble",[0.2,0.21,0.5], [1.0,0.5,3.0], 0.02); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.ensemble_weights",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("prune_ensemble",[0.2,0.21,0.5], [1.0,0.5,3.0], 0.02)
@check("A fixed committee is reproducible",category="quality",concept="ml.ensemble_weights",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("prune_ensemble",[0.2,0.21,0.5], [1.0,0.5,3.0], 0.02); b=s.call("prune_ensemble",[0.2,0.21,0.5], [1.0,0.5,3.0], 0.02); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.ensemble_weights",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("prune_ensemble",[0.1,0.4], [2.0,1.0], 0.0)
 expect.true(got is not None,"hidden committee")
