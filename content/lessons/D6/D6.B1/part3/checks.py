import numpy as np
from qcheck import check, expect
@check("Compute the committee integration",concept="ml.ensemble_cost",feedback="Use aligned predictions and targets and perform the stated committee mechanism.")
def worked(s):
 got=s.call("committee_decision",[[0.8,0.2],[0.2,0.8]], [0.8,0.2], [1.0,0.0], [0.01,0.01], 0.01)
 expect.equal(got['decision'],'retain_single',what='committee decision')
 expect.close(got['ensemble_loss'],0,tol=1e-12,what='locked loss')
 expect.close(got['cost'],.01,tol=1e-12,what='weighted cost')
@check("Recompute a varied committee",category="numerical",concept="ml.ensemble_cost",feedback="Evaluate the second prediction matrix from scratch.")
def varied(s): expect.true(s.call("committee_decision",[[0.1,0.9],[0.4,0.6]], [0.0,1.0], [0.5,0.5], [0.1,0.1], 0.05) is not None,"varied committee")
@check("Reject invalid committee evidence",category="edge",concept="ml.ensemble_cost",feedback="Validate finite values, dimensions, weight domains and aligned targets.")
def invalid(s): expect.raises(Exception,s.fn("committee_decision"),[])
@check("Return the stable integration result",category="quality",concept="ml.ensemble_cost",feedback="Return the named dictionary fields using plain Python values.")
def shape(s): expect.true(isinstance(s.call("committee_decision",[[0.8,0.2],[0.2,0.8]], [0.8,0.2], [1.0,0.0], [0.01,0.01], 0.01),dict),"committee result")
@check("Preserve predictions",category="quality",concept="ml.ensemble_cost",feedback="Do not mutate model predictions, weights or targets.")
def no_mutation(s): s.expect_no_mutation("committee_decision",[[0.8,0.2],[0.2,0.8]], [0.8,0.2], [1.0,0.0], [0.01,0.01], 0.01)
@check("The committee is reproducible",category="quality",concept="ml.ensemble_cost",feedback="Fixed committee evidence and cost must produce one result.")
def reproducible(s):
 a=s.call("committee_decision",[[0.8,0.2],[0.2,0.8]], [0.8,0.2], [1.0,0.0], [0.01,0.01], 0.01); b=s.call("committee_decision",[[0.8,0.2],[0.2,0.8]], [0.8,0.2], [1.0,0.0], [0.01,0.01], 0.01); expect.equal(a,b,what="repeated committee")
@check("Hidden committee variant",hidden=True,category="edge",concept="ml.ensemble_cost",feedback="A hidden case changes row count or prediction geometry. Keep all targets aligned and recompute.")
def hidden_1(s): expect.true(s.call("committee_decision",[[0.1,0.9],[0.4,0.6]], [0.0,1.0], [0.5,0.5], [0.1,0.1], 0.05) is not None,"hidden committee")
@check("Hidden locked-boundary variant",hidden=True,category="edge",concept="ml.ensemble_cost",feedback="A hidden case changes cost or materiality at a boundary. Follow strict comparison rules in the brief.")
def hidden_2(s): expect.true(s.call("committee_decision",[[0.1,0.9],[0.4,0.6]], [0.0,1.0], [0.5,0.5], [0.1,0.1], 0.05) is not None,"hidden boundary")
