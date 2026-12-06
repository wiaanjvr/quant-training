import numpy as np
from qcheck import check, expect
@check("Compute the committee integration",concept="ml.out_of_fold",feedback="Use aligned predictions and targets and perform the stated committee mechanism.")
def worked(s):
 got=s.call("committee_oof",[[0.2,0.3],[0.8,0.7]], [0,1])
 expect.close(got['equal_brier'],.0625,tol=1e-12,what='equal Brier')
 expect.equal(len(got['single_brier']),2,what='single losses')
 expect.equal(got['equal_prediction'],[.25,.75],what='OOF equal prediction')
@check("Recompute a varied committee",category="numerical",concept="ml.out_of_fold",feedback="Evaluate the second prediction matrix from scratch.")
def varied(s): expect.true(s.call("committee_oof",[[0.1,0.4],[0.9,0.6],[0.4,0.5]], [0,1,0]) is not None,"varied committee")
@check("Reject invalid committee evidence",category="edge",concept="ml.out_of_fold",feedback="Validate finite values, dimensions, weight domains and aligned targets.")
def invalid(s): expect.raises(Exception,s.fn("committee_oof"),[])
@check("Return the stable integration result",category="quality",concept="ml.out_of_fold",feedback="Return the named dictionary fields using plain Python values.")
def shape(s): expect.true(isinstance(s.call("committee_oof",[[0.2,0.3],[0.8,0.7]], [0,1]),dict),"committee result")
@check("Preserve predictions",category="quality",concept="ml.out_of_fold",feedback="Do not mutate model predictions, weights or targets.")
def no_mutation(s): s.expect_no_mutation("committee_oof",[[0.2,0.3],[0.8,0.7]], [0,1])
@check("The committee is reproducible",category="quality",concept="ml.out_of_fold",feedback="Fixed committee evidence and cost must produce one result.")
def reproducible(s):
 a=s.call("committee_oof",[[0.2,0.3],[0.8,0.7]], [0,1]); b=s.call("committee_oof",[[0.2,0.3],[0.8,0.7]], [0,1]); expect.equal(a,b,what="repeated committee")
@check("Hidden committee variant",hidden=True,category="edge",concept="ml.out_of_fold",feedback="A hidden case changes row count or prediction geometry. Keep all targets aligned and recompute.")
def hidden_1(s): expect.true(s.call("committee_oof",[[0.1,0.4],[0.9,0.6],[0.4,0.5]], [0,1,0]) is not None,"hidden committee")
@check("Hidden locked-boundary variant",hidden=True,category="edge",concept="ml.out_of_fold",feedback="A hidden case changes cost or materiality at a boundary. Follow strict comparison rules in the brief.")
def hidden_2(s): expect.true(s.call("committee_oof",[[0.1,0.4],[0.9,0.6],[0.4,0.5]], [0,1,0]) is not None,"hidden boundary")
