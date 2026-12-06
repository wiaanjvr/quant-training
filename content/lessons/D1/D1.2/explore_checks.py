from qcheck import check, expect

@check('Calculate the candidate RMSE.', id="e1", concept='ml.train_test_split')
def e1(s):
    got=s.var('rmse')
    expect.close(float(got), 1.4142135623730951, rel=1e-5, tol=1e-5, what='rmse')

@check('Calculate the baseline RMSE.', id="e2", concept='ml.generalisation')
def e2(s):
    got=s.var('baseline_rmse')
    expect.close(float(got), 2.6457513110645907, rel=1e-5, tol=1e-5, what='baseline_rmse')

@check('Subtract candidate RMSE from baseline RMSE.', id="e3", concept='ml.loss_metrics')
def e3(s):
    got=s.var('generalisation_gain')
    expect.close(float(got), 1.2315377486914956, rel=1e-5, tol=1e-5, what='generalisation_gain')
