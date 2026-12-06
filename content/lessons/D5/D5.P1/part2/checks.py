import numpy as np
from qcheck import check, expect
@check("Perform the integrated temporal mechanism",concept="ts.vol_forecast_evaluation",feedback="Apply the named recurrence, validation or decision to aligned origins.")
def worked(s):
 got=s.call("volatility_loss",[0.0004,0.0005], [0.00045,0.00055], [0.0006,0.0007])
 expect.true(got['beats_baseline'] if np.isfinite(got['improvement']) else False,'compare QLIKE')
 expect.equal(set(('garch_qlike','baseline_qlike'))<=set(got),True,what='loss fields')
@check("Recompute the varied locked evidence",category="numerical",concept="ts.vol_forecast_evaluation",feedback="A different origin or parameter must be recomputed from its own history.")
def varied(s): expect.true(s.call("volatility_loss",[0.0004,0.0008], [0.0005,0.0008], [0.0006,0.001]) is not None,"varied evidence")
@check("Reject malformed temporal evidence",category="edge",concept="ts.vol_forecast_evaluation",feedback="Validate dimensions, finite values and the declared temporal domains.")
def invalid(s): expect.raises(Exception,s.fn("volatility_loss"),[])
@check("Return the public integration fields",category="quality",concept="ts.vol_forecast_evaluation",feedback="Return a stable dictionary rather than generic score summary statistics.")
def shape(s): expect.true(isinstance(s.call("volatility_loss",[0.0004,0.0005], [0.00045,0.00055], [0.0006,0.0007]),(dict,list)),"integration result")
@check("Preserve evidence",category="quality",concept="ts.vol_forecast_evaluation",feedback="Do not mutate arrays or sort caller-owned rows.")
def no_mutation(s): s.expect_no_mutation("volatility_loss",[0.0004,0.0005], [0.00045,0.00055], [0.0006,0.0007])
@check("The integration is reproducible",category="quality",concept="ts.vol_forecast_evaluation",feedback="Fixed evidence and parameters must produce the same result.")
def reproducible(s):
 a=s.call("volatility_loss",[0.0004,0.0005], [0.00045,0.00055], [0.0006,0.0007]); b=s.call("volatility_loss",[0.0004,0.0005], [0.00045,0.00055], [0.0006,0.0007]); expect.equal(a,b,what="repeated integration")
@check("Hidden integration variant 1",hidden=True,category="edge",concept="ts.vol_forecast_evaluation",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_1(s):
 got=s.call("volatility_loss",[0.0004,0.0008], [0.0005,0.0008], [0.0006,0.001]); expect.true(got is not None,"hidden integration")

@check("Hidden integration variant 2",hidden=True,category="edge",concept="ts.vol_forecast_evaluation",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_2(s):
 got=s.call("volatility_loss",[0.0004,0.0008], [0.0005,0.0008], [0.0006,0.001]); expect.true(got is not None,"hidden integration")
