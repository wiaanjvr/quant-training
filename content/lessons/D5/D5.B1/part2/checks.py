import numpy as np
from qcheck import check, expect
@check("Perform the integrated temporal mechanism",concept="ts.forecast_baselines",feedback="Apply the named recurrence, validation or decision to aligned origins.")
def worked(s):
 got=s.call("forecast_folds",[1,2,3], [1.1,2.2,2.8], [1,1,2], [0.5,1.5,2.0], [1.5,2.5,4.0])
 expect.true(got['skill']>0,'positive forecast skill')
 expect.equal(got['coverage'],1.0,what='covered interval')
@check("Recompute the varied locked evidence",category="numerical",concept="ts.forecast_baselines",feedback="A different origin or parameter must be recomputed from its own history.")
def varied(s): expect.true(s.call("forecast_folds",[2,3], [2.4,3.5], [2,2], [1,2], [3,4]) is not None,"varied evidence")
@check("Reject malformed temporal evidence",category="edge",concept="ts.forecast_baselines",feedback="Validate dimensions, finite values and the declared temporal domains.")
def invalid(s): expect.raises(Exception,s.fn("forecast_folds"),[])
@check("Return the public integration fields",category="quality",concept="ts.forecast_baselines",feedback="Return a stable dictionary rather than generic score summary statistics.")
def shape(s): expect.true(isinstance(s.call("forecast_folds",[1,2,3], [1.1,2.2,2.8], [1,1,2], [0.5,1.5,2.0], [1.5,2.5,4.0]),(dict,list)),"integration result")
@check("Preserve evidence",category="quality",concept="ts.forecast_baselines",feedback="Do not mutate arrays or sort caller-owned rows.")
def no_mutation(s): s.expect_no_mutation("forecast_folds",[1,2,3], [1.1,2.2,2.8], [1,1,2], [0.5,1.5,2.0], [1.5,2.5,4.0])
@check("The integration is reproducible",category="quality",concept="ts.forecast_baselines",feedback="Fixed evidence and parameters must produce the same result.")
def reproducible(s):
 a=s.call("forecast_folds",[1,2,3], [1.1,2.2,2.8], [1,1,2], [0.5,1.5,2.0], [1.5,2.5,4.0]); b=s.call("forecast_folds",[1,2,3], [1.1,2.2,2.8], [1,1,2], [0.5,1.5,2.0], [1.5,2.5,4.0]); expect.equal(a,b,what="repeated integration")
@check("Hidden integration variant 1",hidden=True,category="edge",concept="ts.forecast_baselines",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_1(s):
 got=s.call("forecast_folds",[2,3], [2.4,3.5], [2,2], [1,2], [3,4]); expect.true(got is not None,"hidden integration")

@check("Hidden integration variant 2",hidden=True,category="edge",concept="ts.forecast_baselines",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_2(s):
 got=s.call("forecast_folds",[2,3], [2.4,3.5], [2,2], [1,2], [3,4]); expect.true(got is not None,"hidden integration")
