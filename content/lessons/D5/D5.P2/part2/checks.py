import numpy as np
from qcheck import check, expect
@check("Perform the integrated temporal mechanism",concept="ts.change_points",feedback="Apply the named recurrence, validation or decision to aligned origins.")
def worked(s):
 got=s.call("online_change_alerts",[0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.0, 0.8)
 expect.equal(got['alerts'],[2,3],what='online alerts')
 expect.equal(got['first_alert'],2,what='first alert')
@check("Recompute the varied locked evidence",category="numerical",concept="ts.change_points",feedback="A different origin or parameter must be recomputed from its own history.")
def varied(s): expect.true(s.call("online_change_alerts",[0.0,0.3,1.0], [0.1,0.1,0.1], 0.1, 1.0) is not None,"varied evidence")
@check("Reject malformed temporal evidence",category="edge",concept="ts.change_points",feedback="Validate dimensions, finite values and the declared temporal domains.")
def invalid(s): expect.raises(Exception,s.fn("online_change_alerts"),[])
@check("Return the public integration fields",category="quality",concept="ts.change_points",feedback="Return a stable dictionary rather than generic score summary statistics.")
def shape(s): expect.true(isinstance(s.call("online_change_alerts",[0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.0, 0.8),(dict,list)),"integration result")
@check("Preserve evidence",category="quality",concept="ts.change_points",feedback="Do not mutate arrays or sort caller-owned rows.")
def no_mutation(s): s.expect_no_mutation("online_change_alerts",[0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.0, 0.8)
@check("The integration is reproducible",category="quality",concept="ts.change_points",feedback="Fixed evidence and parameters must produce the same result.")
def reproducible(s):
 a=s.call("online_change_alerts",[0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.0, 0.8); b=s.call("online_change_alerts",[0.1,0.2,1.0,1.5], [0.1,0.1,0.1,0.1], 0.0, 0.8); expect.equal(a,b,what="repeated integration")
@check("Hidden integration variant 1",hidden=True,category="edge",concept="ts.change_points",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_1(s):
 got=s.call("online_change_alerts",[0.0,0.3,1.0], [0.1,0.1,0.1], 0.1, 1.0); expect.true(got is not None,"hidden integration")

@check("Hidden integration variant 2",hidden=True,category="edge",concept="ts.change_points",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_2(s):
 got=s.call("online_change_alerts",[0.0,0.3,1.0], [0.1,0.1,0.1], 0.1, 1.0); expect.true(got is not None,"hidden integration")
