from qcheck import check, expect

@check('Use a log-odds log(4).', id="e1", concept='ml.logistic_regression')
def e1(s):
    got=s.var('probability')
    expect.close(float(got), 0.8, rel=1e-5, tol=1e-5, what='probability')

@check('Calculate all-routine accuracy in the 0.5 per cent event case.', id="e2", concept='ml.cross_entropy')
def e2(s):
    got=s.var('majority_accuracy')
    expect.close(float(got), 0.995, rel=1e-5, tol=1e-5, what='majority_accuracy')

@check('The majority rule finds no urgent events.', id="e3", concept='ml.classification_metrics')
def e3(s):
    got=s.var('rare_event_recall')
    expect.close(float(got), 0.0, rel=1e-5, tol=1e-5, what='rare_event_recall')
