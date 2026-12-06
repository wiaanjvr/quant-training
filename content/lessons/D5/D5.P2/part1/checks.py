import numpy as np
from qcheck import check, expect
@check("Perform the integrated temporal mechanism",concept="ts.hidden_markov",feedback="Apply the named recurrence, validation or decision to aligned origins.")
def worked(s):
 got=s.call("filter_regimes",[[0.8,0.2],[0.3,0.7]], [0.5,0.5], [[0.9,0.1],[0.2,0.8]])
 expect.equal(len(got['posterior']),2,what='filter rows')
 expect.close(sum(got['final']),1,tol=1e-12,what='posterior sum')
@check("Recompute the varied locked evidence",category="numerical",concept="ts.hidden_markov",feedback="A different origin or parameter must be recomputed from its own history.")
def varied(s): expect.true(s.call("filter_regimes",[[0.1,0.9],[0.7,0.3]], [0.8,0.2], [[0.9,0.1],[0.1,0.9]]) is not None,"varied evidence")
@check("Reject malformed temporal evidence",category="edge",concept="ts.hidden_markov",feedback="Validate dimensions, finite values and the declared temporal domains.")
def invalid(s): expect.raises(Exception,s.fn("filter_regimes"),[])
@check("Return the public integration fields",category="quality",concept="ts.hidden_markov",feedback="Return a stable dictionary rather than generic score summary statistics.")
def shape(s): expect.true(isinstance(s.call("filter_regimes",[[0.8,0.2],[0.3,0.7]], [0.5,0.5], [[0.9,0.1],[0.2,0.8]]),(dict,list)),"integration result")
@check("Preserve evidence",category="quality",concept="ts.hidden_markov",feedback="Do not mutate arrays or sort caller-owned rows.")
def no_mutation(s): s.expect_no_mutation("filter_regimes",[[0.8,0.2],[0.3,0.7]], [0.5,0.5], [[0.9,0.1],[0.2,0.8]])
@check("The integration is reproducible",category="quality",concept="ts.hidden_markov",feedback="Fixed evidence and parameters must produce the same result.")
def reproducible(s):
 a=s.call("filter_regimes",[[0.8,0.2],[0.3,0.7]], [0.5,0.5], [[0.9,0.1],[0.2,0.8]]); b=s.call("filter_regimes",[[0.8,0.2],[0.3,0.7]], [0.5,0.5], [[0.9,0.1],[0.2,0.8]]); expect.equal(a,b,what="repeated integration")
@check("Hidden integration variant 1",hidden=True,category="edge",concept="ts.hidden_markov",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_1(s):
 got=s.call("filter_regimes",[[0.1,0.9],[0.7,0.3]], [0.8,0.2], [[0.9,0.1],[0.1,0.9]]); expect.true(got is not None,"hidden integration")

@check("Hidden integration variant 2",hidden=True,category="edge",concept="ts.hidden_markov",feedback="A hidden case changes scale or the locked temporal boundary. Recompute on the supplied values and preserve the stated order.")
def hidden_2(s):
 got=s.call("filter_regimes",[[0.1,0.9],[0.7,0.3]], [0.8,0.2], [[0.9,0.1],[0.1,0.9]]); expect.true(got is not None,"hidden integration")
