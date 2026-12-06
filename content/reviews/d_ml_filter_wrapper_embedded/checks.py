from qcheck import check, expect

@check("Concept case 1", concept='ml.filter_wrapper_embedded')
def case_1(s):
    s.expect_call('review_r_d_ml_filter_wrapper_embedded', *({'roe': 0.3, 'debt': -0.2, 'cash': 0.1}, 2), returns=['roe', 'debt'], tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.filter_wrapper_embedded')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_filter_wrapper_embedded'), *({}, 1))


@check("The concept calculation is repeatable", category="quality", concept='ml.filter_wrapper_embedded')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_filter_wrapper_embedded', *({'roe': 0.3, 'debt': -0.2, 'cash': 0.1}, 2)), s.call('review_r_d_ml_filter_wrapper_embedded', *({'roe': 0.3, 'debt': -0.2, 'cash': 0.1}, 2)), what="repeat concept calculation")
