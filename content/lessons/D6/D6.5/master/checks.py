import numpy as np
from qcheck import check, expect
@check("Compute the Blending mechanism",concept="ml.blending",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("audit_temporal_blend",[0.8,0.2], [0.2,0.8], [0.8,0.2], [0.9,0.1], [0.1,0.9], [0.8,0.2])
 expect.equal(got['weight'],1.0,what='locked blend weight')
 expect.close(got['test_loss'],.01,tol=1e-12,what='locked test loss')
 expect.equal(got['decision'],'use_blend',what='temporal decision')
@check("Recompute a varied committee",category="numerical",concept="ml.blending",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("audit_temporal_blend",[0.2,0.6], [0.8,0.4], [0.5,0.5], [0.3], [0.7], [0.5]); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.blending",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("audit_temporal_blend"),[])
@check("Return the public committee result",category="quality",concept="ml.blending",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("audit_temporal_blend",[0.8,0.2], [0.2,0.8], [0.8,0.2], [0.9,0.1], [0.1,0.9], [0.8,0.2]); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.blending",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("audit_temporal_blend",[0.8,0.2], [0.2,0.8], [0.8,0.2], [0.9,0.1], [0.1,0.9], [0.8,0.2])
@check("A fixed committee is reproducible",category="quality",concept="ml.blending",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("audit_temporal_blend",[0.8,0.2], [0.2,0.8], [0.8,0.2], [0.9,0.1], [0.1,0.9], [0.8,0.2]); b=s.call("audit_temporal_blend",[0.8,0.2], [0.2,0.8], [0.8,0.2], [0.9,0.1], [0.1,0.9], [0.8,0.2]); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.blending",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("audit_temporal_blend",[0.2,0.6], [0.8,0.4], [0.5,0.5], [0.3], [0.7], [0.5])
 expect.true(got is not None,"hidden committee")

@check("Hidden ensemble variant 2",hidden=True,category="edge",concept="ml.blending",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_2(s):
 got=s.call("audit_temporal_blend",[0.2,0.6], [0.8,0.4], [0.5,0.5], [0.3], [0.7], [0.5])
 expect.true(got is not None,"hidden committee")
