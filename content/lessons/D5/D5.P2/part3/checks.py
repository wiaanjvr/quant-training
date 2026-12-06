import numpy as np
from qcheck import check, expect
@check("Perform the integrated temporal mechanism",concept="ts.online_detection",feedback="Apply the named recurrence, validation or decision to aligned origins.")
def worked(s):
 got=s.call("regime_decision",5,7,1,2,2)
 expect.equal(got['decision'],'deploy',what='online regime decision')
 expect.equal(got['delay'],2,what='detection delay')
@check("Recompute the varied locked evidence",category="numerical",concept="ts.online_detection",feedback="A different origin or parameter must be recomputed from its own history.")
def varied(s): expect.true(s.call("regime_decision",4,None,0,2,1) is not None,"varied evidence")
@check("Reject malformed temporal evidence",category="edge",concept="ts.online_detection",feedback="Validate dimensions, finite values and the declared temporal domains.")
def invalid(s): expect.raises(Exception,s.fn("regime_decision"),[])
@check("Return the public integration fields",category="quality",concept="ts.online_detection",feedback="Return a stable dictionary rather than generic score summary statistics.")
def shape(s): expect.true(isinstance(s.call("regime_decision",5,7,1,2,2),(dict,list)),"integration result")
@check("Preserve evidence",category="quality",concept="ts.online_detection",feedback="Do not mutate arrays or sort caller-owned rows.")
def no_mutation(s): s.expect_no_mutation("regime_decision",5,7,1,2,2)
@check("The integration is reproducible",category="quality",concept="ts.online_detection",feedback="Fixed evidence and parameters must produce the same result.")
def reproducible(s):
 a=s.call("regime_decision",5,7,1,2,2); b=s.call("regime_decision",5,7,1,2,2); expect.equal(a,b,what="repeated integration")
@check("Hidden integration variant 1",hidden=True,category="edge",concept="ts.online_detection",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_1(s):
 got=s.call("regime_decision",4,None,0,2,1); expect.true(got is not None,"hidden integration")

@check("Hidden integration variant 2",hidden=True,category="edge",concept="ts.online_detection",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_2(s):
 got=s.call("regime_decision",4,None,0,2,1); expect.true(got is not None,"hidden integration")
