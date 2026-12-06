from qcheck import check, expect

@check("The interface returns the required parameter evidence", concept='dl.sgd_momentum_adam')
def result_shape(s):
    got=s.call('adam_step', 0.5, 0, 0, 0.2, 1, 0.01)
    for key in ('parameter', 'first_moment', 'second_moment', 'normalised_step'): expect.true(key in got, f"Missing required result {key}")

@check("The central first_moment calculation is correct for case 1", category="numerical", concept='dl.sgd_momentum_adam')
def numerical_case_1(s):
    got=s.call('adam_step', 0.5, 0, 0, 0.2, 1, 0.01)
    expect.close(got['first_moment'], 0.019999999999999997, tol=1e-8, what='first_moment')

@check("The central second_moment calculation is correct for case 2", category="numerical", concept='dl.sgd_momentum_adam')
def numerical_case_2(s):
    got=s.call('adam_step', 1, 0.1, 0.04, -0.1, 2, 0.005)
    expect.close(got['second_moment'], 0.039970000000000006, tol=1e-8, what='second_moment')

@check("The diagnostic reports normalised step consistently", category="quality", concept='dl.sgd_momentum_adam')
def diagnostic_consistency(s):
    got=s.call('adam_step', 0.5, 0, 0, 0.2, 1, 0.01)
    expect.close(got['normalised_step'], 0.009999999500000023, tol=1e-8, what='normalised_step')

@check("The implementation is documented at the firm interface", category="quality", concept='dl.sgd_momentum_adam')
def documented(s):
    expect.true(s.has_docstring('adam_step'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='dl.sgd_momentum_adam')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('adam_step'), *(1, 0, 0, 1, 0))
