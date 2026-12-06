from qcheck import check, expect

@check('Set the final training boundary for four expanding folds.', id="e1", concept='ml.kfold')
def e1(s):
    got=s.var('last_train_end')
    expect.equal(got, 100, what='last_train_end')

@check('Set the final test start.', id="e2", concept='ml.grouped_time_cv')
def e2(s):
    got=s.var('fold_test_start')
    expect.equal(got, 100, what='fold_test_start')

@check('Count the folds honestly.', id="e3", concept='ml.cv_uncertainty')
def e3(s):
    got=s.var('fold_count')
    expect.equal(got, 4, what='fold_count')
