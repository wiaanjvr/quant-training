from qcheck import check, expect

@check('Set the final training loss for an overfit tree.', id="e1", concept='ml.bias_variance')
def e1(s):
    got=s.var('final_train_loss')
    expect.close(float(got), 0.01, rel=1e-5, tol=1e-5, what='final_train_loss')

@check('Set the larger validation loss.', id="e2", concept='ml.overfitting')
def e2(s):
    got=s.var('final_validation_loss')
    expect.close(float(got), 0.12, rel=1e-5, tol=1e-5, what='final_validation_loss')

@check('Compute the final gap.', id="e3", concept='ml.learning_curves')
def e3(s):
    got=s.var('diagnosis_gap')
    expect.close(float(got), 0.11, rel=1e-5, tol=1e-5, what='diagnosis_gap')
