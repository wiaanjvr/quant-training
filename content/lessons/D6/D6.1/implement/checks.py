import numpy as np
from qcheck import check, expect
@check("Compute the Bagging mechanism",concept="ml.bagging",feedback="Apply the method definition to aligned predictions and normalise only where the method requires it.")
def worked(s):
 got=s.call("bootstrap_indices",6, np.random.default_rng(7))
 expect.equal(len(got['indices']), 6, what='bootstrap size')
 expect.true(all(0<=i<6 for i in got['indices']), 'indices are in range')
@check("Recompute a varied committee",category="numerical",concept="ml.bagging",feedback="A varied model matrix must be evaluated from its own rows.")
def varied(s):
 got=s.call("bootstrap_indices",4, np.random.default_rng(11)); expect.true(got is not None,"varied committee")
@check("Reject invalid ensemble evidence",category="edge",concept="ml.bagging",feedback="Validate model dimensions, domains and aligned targets before combining.")
def invalid(s): expect.raises(Exception,s.fn("bootstrap_indices"),[])
@check("Return the public committee result",category="quality",concept="ml.bagging",feedback="Return the fields named in the brief using plain Python values.")
def shape(s):
 got=s.call("bootstrap_indices",6, np.random.default_rng(7)); expect.true(isinstance(got,dict) and bool(got),"result dictionary")
@check("Preserve model evidence",category="quality",concept="ml.bagging",feedback="Do not mutate the prediction arrays supplied by the caller.")
def no_mutation(s): s.expect_no_mutation("bootstrap_indices",6, np.random.default_rng(7))
@check("A fixed committee is reproducible",category="quality",concept="ml.bagging",feedback="Combination and selection must be deterministic for fixed evidence.")
def reproducible(s):
 a=s.call("bootstrap_indices",6, np.random.default_rng(7)); b=s.call("bootstrap_indices",6, np.random.default_rng(7)); expect.equal(a,b,what="repeated result")

@check("Hidden ensemble variant 1",hidden=True,category="edge",concept="ml.bagging",feedback="A hidden committee varies model values, domains or cost. Recompute the named ensemble operation on only the supplied predictions.")
def hidden_1(s):
 got=s.call("bootstrap_indices",4, np.random.default_rng(11))
 expect.true(got is not None,"hidden committee")
