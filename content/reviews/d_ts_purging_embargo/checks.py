import numpy as np
from qcheck import check, expect
@check("Recall the named mechanism",concept="ts.purging_embargo",feedback="Apply the defining formula for ts.purging_embargo; keep the row or time order and do not return generic summary statistics.")
def worked(s):
 got=s.call("review_d_ts_purging_embargo",12, 6, 2)
 expect.equal(got['folds'][0]['test'],[6,8],what='first test window')
 expect.equal(got['folds'][-1]['test'],[10,12],what='last test window')
@check("Recompute a varied case",category="numerical",concept="ts.purging_embargo",feedback="Calculate from the second evidence set; do not hard-code the first answer.")
def varied(s):
 got=s.call("review_d_ts_purging_embargo",10, 5, 1); expect.true(got is not None,"varied recall")
@check("Invalid evidence is rejected",category="edge",concept="ts.purging_embargo",feedback="Validate empty, incompatible or out-of-domain concept inputs before the calculation.")
def invalid(s): expect.raises(Exception,s.fn("review_d_ts_purging_embargo"),[])
