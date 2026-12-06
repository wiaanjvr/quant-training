from qcheck import check, expect

@check('Compute the majority baseline.', id="e1", concept='ml.naive_bayes')
def e1(s):
    got=s.var('routine_accuracy')
    expect.close(float(got), 0.995, rel=1e-5, tol=1e-5, what='routine_accuracy')

@check('The majority rule misses every urgent message.', id="e2", concept='ml.generative_discriminative')
def e2(s):
    got=s.var('urgent_recall')
    expect.close(float(got), 0.0, rel=1e-5, tol=1e-5, what='urgent_recall')

@check('Use a smoothed one-out-of-four likelihood.', id="e3", concept='ml.class_imbalance')
def e3(s):
    got=s.var('smoothed_likelihood')
    expect.close(float(got), 0.25, rel=1e-5, tol=1e-5, what='smoothed_likelihood')
