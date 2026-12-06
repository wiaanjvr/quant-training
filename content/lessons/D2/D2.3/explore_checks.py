from qcheck import check, expect

@check('Use a symmetric quadratic basis.', id="e1", concept='ml.basis_expansion')
def e1(s):
    got=s.var('degree_two_coefficients')
    expect.equal(got, [1.0, 0.0, 1.0], what='degree_two_coefficients')

@check('Choose a quadratic rather than degree ten.', id="e2", concept='ml.complexity_control')
def e2(s):
    got=s.var('chosen_degree')
    expect.equal(got, 2, what='chosen_degree')

@check('Do not claim validation outside the observed support.', id="e3", concept='ml.complexity_control')
def e3(s):
    got=s.var('outside_support')
    expect.true(got is False, "Apply the concept to set outside_support.")
