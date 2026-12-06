from qcheck import check, expect

@check("Concept case 1", concept='ml.preprocessing_leakage')
def case_1(s):
    s.expect_call('review_r_d_ml_preprocessing_leakage', *([{'name': 'cash', 'available_on': '2024-01-02'}, {'name': 'cut', 'available_on': '2024-06-02'}], '2024-06-01'), returns=['cut'], tol=1e-8)

@check("Concept case 2", concept='ml.preprocessing_leakage')
def case_2(s):
    s.expect_call('review_r_d_ml_preprocessing_leakage', *([{'name': 'cash', 'available_on': '2024-01-02'}], '2024-06-01'), returns=[], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.preprocessing_leakage')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_preprocessing_leakage'), *([{'name': 'cash'}], '2024-06-01'))
