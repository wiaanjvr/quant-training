from qcheck import check, expect

@check("Concept case 1", concept='ml.selection_leakage')
def case_1(s):
    s.expect_call('review_r_d_ml_selection_leakage', *({'roe': 0.3, 'debt': -0.2, 'cash': 0.1}, 2), returns=['roe', 'debt'], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.selection_leakage')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_selection_leakage'), *({}, 1))


@check("The concept calculation is repeatable", category="quality", concept='ml.selection_leakage')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_selection_leakage', *({'roe': 0.3, 'debt': -0.2, 'cash': 0.1}, 2)), s.call('review_r_d_ml_selection_leakage', *({'roe': 0.3, 'debt': -0.2, 'cash': 0.1}, 2)), what="repeat concept calculation")
