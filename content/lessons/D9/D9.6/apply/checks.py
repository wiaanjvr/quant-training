from qcheck import check, expect

@check("The interface returns the required alerts evidence", concept='ml.transaction_anomalies')
def result_shape(s):
    got=s.call('triage_alerts', [0.5, 2.1, 3.2], ['routine', 'cash', 'identity'], 1.5, 2)
    for key in ('alerts', 'alert_count', 'suppressed', 'top_score'): expect.true(key in got, f"Missing required result {key}")

@check("The central alert_count calculation is correct for case 1", category="numerical", concept='ml.transaction_anomalies')
def numerical_case_1(s):
    got=s.call('triage_alerts', [0.5, 2.1, 3.2], ['routine', 'cash', 'identity'], 1.5, 2)
    expect.close(got['alert_count'], 2, tol=1e-8, what='alert_count')

@check("The central suppressed calculation is correct for case 2", category="numerical", concept='ml.transaction_anomalies')
def numerical_case_2(s):
    got=s.call('triage_alerts', [2.0, 1.0], ['a', 'b'], 1.0, 1)
    expect.close(got['suppressed'], 1, tol=1e-8, what='suppressed')

@check("The diagnostic reports top score consistently", category="quality", concept='ml.transaction_anomalies')
def diagnostic_consistency(s):
    got=s.call('triage_alerts', [0.5, 2.1, 3.2], ['routine', 'cash', 'identity'], 1.5, 2)
    expect.close(got['top_score'], 3.2, tol=1e-8, what='top_score')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.transaction_anomalies')
def documented(s):
    expect.true(s.has_docstring('triage_alerts'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.transaction_anomalies')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('triage_alerts'), *([], []))
