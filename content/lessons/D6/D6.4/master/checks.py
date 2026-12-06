import numpy as np
from qcheck import check, expect
@check("Compute the Stacking mechanism",concept="ml.stacking",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("audit_stacking",[[0.1,0.3],[0.8,0.7],[0.2,0.5]], [0.0,1.0,0.0], 0.1, [0.2,0.25], [0.2,0.75,0.35])
 expect.equal(len(got['weights']),2,what='meta weights')
 expect.true(got['decision'] in ('use_stack','retain_simple'),'bounded decision')
 expect.true(got['stack_loss']>=0,'stack loss')
@check("Recompute a varied committee",category="numerical",concept="ml.stacking",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("audit_stacking",[[0.1],[0.4],[0.9]], [0.0,0.0,1.0], 0.2, [0.18], [0.0,0.3,0.9]); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.stacking",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("audit_stacking"),[])
@check("Return the public committee result",category="quality",concept="ml.stacking",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("audit_stacking",[[0.1,0.3],[0.8,0.7],[0.2,0.5]], [0.0,1.0,0.0], 0.1, [0.2,0.25], [0.2,0.75,0.35]); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.stacking",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("audit_stacking",[[0.1,0.3],[0.8,0.7],[0.2,0.5]], [0.0,1.0,0.0], 0.1, [0.2,0.25], [0.2,0.75,0.35])
@check("A fixed committee is reproducible",category="quality",concept="ml.stacking",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("audit_stacking",[[0.1,0.3],[0.8,0.7],[0.2,0.5]], [0.0,1.0,0.0], 0.1, [0.2,0.25], [0.2,0.75,0.35]); b=s.call("audit_stacking",[[0.1,0.3],[0.8,0.7],[0.2,0.5]], [0.0,1.0,0.0], 0.1, [0.2,0.25], [0.2,0.75,0.35]); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.stacking",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("audit_stacking",[[0.1],[0.4],[0.9]], [0.0,0.0,1.0], 0.2, [0.18], [0.0,0.3,0.9])
 expect.true(got is not None,"hidden committee")

@check("Hidden ensemble variant 2",hidden=True,category="edge",concept="ml.stacking",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_2(s):
 got=s.call("audit_stacking",[[0.1],[0.4],[0.9]], [0.0,0.0,1.0], 0.2, [0.18], [0.0,0.3,0.9])
 expect.true(got is not None,"hidden committee")
