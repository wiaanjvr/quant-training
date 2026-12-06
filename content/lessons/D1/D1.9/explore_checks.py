from qcheck import check, expect

@check('Subtract baseline loss from permuted loss.', id="e1", concept='ml.permutation_importance')
def e1(s):
    got=s.var('importance')
    expect.close(float(got), 0.07, rel=1e-5, tol=1e-5, what='importance')

@check('Average the repeated permutation losses.', id="e2", concept='ml.partial_dependence')
def e2(s):
    got=s.var('permuted_mean')
    expect.close(float(got), 0.42, rel=1e-5, tol=1e-5, what='permuted_mean')

@check('A permutation effect is not causal.', id="e3", concept='ml.interpretability_limits')
def e3(s):
    got=s.var('causal_claim')
    expect.true(got is False, "Apply the concept to set causal_claim.")
