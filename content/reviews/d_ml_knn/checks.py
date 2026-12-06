from qcheck import check, expect

@check("Concept case 1", concept='ml.knn')
def case_1(s):
    s.expect_call('review_r_d_ml_knn', *([1.0, 0.0], [([0.0, 0.0], 'a'), ([1.0, 1.0], 'a'), ([9.0, 9.0], 'b')], 3), returns='a', tol=1e-8)

@check("Edge case is rejected", category="edge", concept='ml.knn')
def edge(s):
    expect.raises(ValueError, s.fn('review_r_d_ml_knn'), *([], [], 1))


@check("The concept calculation is repeatable", category="quality", concept='ml.knn')
def repeatable(s):
    expect.equal(s.call('review_r_d_ml_knn', *([1.0, 0.0], [([0.0, 0.0], 'a'), ([1.0, 1.0], 'a'), ([9.0, 9.0], 'b')], 3)), s.call('review_r_d_ml_knn', *([1.0, 0.0], [([0.0, 0.0], 'a'), ([1.0, 1.0], 'a'), ([9.0, 9.0], 'b')], 3)), what="repeat concept calculation")
