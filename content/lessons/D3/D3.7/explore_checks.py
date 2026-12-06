from qcheck import check, expect

@check('An identical pair has RBF similarity one.', id="e1", concept='ml.svm_margin')
def e1(s):
    got=s.var('identical_kernel')
    expect.close(float(got), 1.0, rel=1e-5, tol=1e-5, what='identical_kernel')

@check('Compute exp(-1) for squared distance 2 and gamma 0.5.', id="e2", concept='ml.kernels')
def e2(s):
    got=s.var('unit_pair_kernel')
    expect.close(float(got), 0.367879, rel=1e-5, tol=1e-5, what='unit_pair_kernel')

@check('Increasing C usually permits a narrower soft margin.', id="e3", concept='ml.svm_regularisation')
def e3(s):
    got=s.var('high_c_margin')
    expect.equal(got, 'narrower', what='high_c_margin')
