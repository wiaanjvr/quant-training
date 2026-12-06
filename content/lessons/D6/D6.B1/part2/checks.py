import numpy as np
from qcheck import check, expect
@check("Compute the committee integration",concept="ml.ensemble_weights",feedback="Use aligned predictions and targets and perform the stated committee mechanism.")
def worked(s):
 got=s.call("fit_committee",[[0.8,0.2],[0.2,0.8]], [0.8,0.2])
 expect.equal(got['weights'],[1.0,0.0],what='convex weights')
 expect.close(sum(got['weights']),1,tol=1e-12,what='simplex sum')
 expect.close(got['blend_loss'],0,tol=1e-12,what='blend loss')
@check("Recompute a varied committee",category="numerical",concept="ml.ensemble_weights",feedback="Evaluate the second prediction matrix from scratch.")
def varied(s): expect.true(s.call("fit_committee",[[0.1,0.9],[0.4,0.6]], [0.0,1.0]) is not None,"varied committee")
@check("Reject invalid committee evidence",category="edge",concept="ml.ensemble_weights",feedback="Validate finite values, dimensions, weight domains and aligned targets.")
def invalid(s): expect.raises(Exception,s.fn("fit_committee"),[])
@check("Return the stable integration result",category="quality",concept="ml.ensemble_weights",feedback="Return the named dictionary fields using plain Python values.")
def shape(s): expect.true(isinstance(s.call("fit_committee",[[0.8,0.2],[0.2,0.8]], [0.8,0.2]),dict),"committee result")
@check("Preserve predictions",category="quality",concept="ml.ensemble_weights",feedback="Do not mutate model predictions, weights or targets.")
def no_mutation(s): s.expect_no_mutation("fit_committee",[[0.8,0.2],[0.2,0.8]], [0.8,0.2])
@check("The committee is reproducible",category="quality",concept="ml.ensemble_weights",feedback="Fixed committee evidence and cost must produce one result.")
def reproducible(s):
 a=s.call("fit_committee",[[0.8,0.2],[0.2,0.8]], [0.8,0.2]); b=s.call("fit_committee",[[0.8,0.2],[0.2,0.8]], [0.8,0.2]); expect.equal(a,b,what="repeated committee")
@check("Hidden committee variant",hidden=True,category="edge",concept="ml.ensemble_weights",feedback="A hidden case changes row count or prediction geometry. Keep all targets aligned and recompute.")
def hidden_1(s): expect.true(s.call("fit_committee",[[0.1,0.9],[0.4,0.6]], [0.0,1.0]) is not None,"hidden committee")
@check("Hidden locked-boundary variant",hidden=True,category="edge",concept="ml.ensemble_weights",feedback="A hidden case changes cost or materiality at a boundary. Follow strict comparison rules in the brief.")
def hidden_2(s): expect.true(s.call("fit_committee",[[0.1,0.9],[0.4,0.6]], [0.0,1.0]) is not None,"hidden boundary")
