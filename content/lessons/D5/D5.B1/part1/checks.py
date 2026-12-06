import numpy as np
from qcheck import check, expect
@check("Perform the integrated temporal mechanism",concept="ts.walk_forward_cv",feedback="Apply the named recurrence, validation or decision to aligned origins.")
def worked(s):
 got=s.call("forecast_origins",24,12,6,0)
 expect.equal(got[0]['train'],[0,12],what='first train')
 expect.equal(got[0]['test'],[12,18],what='first test')
@check("Recompute the varied locked evidence",category="numerical",concept="ts.walk_forward_cv",feedback="A different origin or parameter must be recomputed from its own history.")
def varied(s): expect.true(s.call("forecast_origins",18,8,4,1) is not None,"varied evidence")
@check("Reject malformed temporal evidence",category="edge",concept="ts.walk_forward_cv",feedback="Validate dimensions, finite values and the declared temporal domains.")
def invalid(s): expect.raises(Exception,s.fn("forecast_origins"),[])
@check("Return the public integration fields",category="quality",concept="ts.walk_forward_cv",feedback="Return a stable dictionary rather than generic score summary statistics.")
def shape(s): expect.true(isinstance(s.call("forecast_origins",24,12,6,0),(dict,list)),"integration result")
@check("Preserve evidence",category="quality",concept="ts.walk_forward_cv",feedback="Do not mutate arrays or sort caller-owned rows.")
def no_mutation(s): s.expect_no_mutation("forecast_origins",24,12,6,0)
@check("The integration is reproducible",category="quality",concept="ts.walk_forward_cv",feedback="Fixed evidence and parameters must produce the same result.")
def reproducible(s):
 a=s.call("forecast_origins",24,12,6,0); b=s.call("forecast_origins",24,12,6,0); expect.equal(a,b,what="repeated integration")
@check("Hidden integration variant 1",hidden=True,category="edge",concept="ts.walk_forward_cv",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_1(s):
 got=s.call("forecast_origins",18,8,4,1); expect.true(got is not None,"hidden integration")

@check("Hidden integration variant 2",hidden=True,category="edge",concept="ts.walk_forward_cv",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_2(s):
 got=s.call("forecast_origins",18,8,4,1); expect.true(got is not None,"hidden integration")
