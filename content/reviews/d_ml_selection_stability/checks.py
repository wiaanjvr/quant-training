from qcheck import check, expect

@check("Concept case 1", concept='ml.selection_stability')
def case_1(s):
    s.expect_call('review_r_d_ml_selection_stability', *([['roe', 'debt'], ['roe', 'cash']], 1.0), returns=['roe'], tol=1e-8)

@check("Concept case 2", concept='ml.selection_stability')
def case_2(s):
    s.expect_call('review_r_d_ml_selection_stability', *([['a'], ['b']], 0.5), returns=['a', 'b'], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.selection_stability')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_selection_stability'), *([], 0.5))
