from qcheck import check, expect

@check("Project case 1", concept='ml.knn')
def case_1(s):
    s.expect_call('classifier_bakeoff_decision', *({'forest': {'gap': 0.055, 'se': 0.005}, 'knn': {'gap': 0.01, 'se': 0.02}}, 0.03, True), returns={'decision': 'forest', 'refusal': 'A model with unclear reasons, weak calibration or improvement within fold noise is refused.', 'limitations': 'One historical panel and a small number of folds cannot prove future downgrade prediction or justify autonomous decisions.'}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.knn')
def invalid(s):
    expect.raises(ValueError, s.fn('classifier_bakeoff_decision'), *({}, 0.1, True))

@check("The public function is documented", category="quality", concept='ml.knn')
def documented(s):
    expect.true(s.has_docstring('classifier_bakeoff_decision'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.knn')
def repeatable_visible(s):
    one=s.call('classifier_bakeoff_decision', *({'forest': {'gap': 0.055, 'se': 0.005}, 'knn': {'gap': 0.01, 'se': 0.02}}, 0.03, True))
    expect.equal(one,s.call('classifier_bakeoff_decision', *({'forest': {'gap': 0.055, 'se': 0.005}, 'knn': {'gap': 0.01, 'se': 0.02}}, 0.03, True)),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.knn', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('classifier_bakeoff_decision', *({'forest': {'gap': 0.055, 'se': 0.005}, 'knn': {'gap': 0.01, 'se': 0.02}}, 0.03, True), returns={'decision': 'forest', 'refusal': 'A model with unclear reasons, weak calibration or improvement within fold noise is refused.', 'limitations': 'One historical panel and a small number of folds cannot prove future downgrade prediction or justify autonomous decisions.'}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.knn', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('classifier_bakeoff_decision', *({'forest': {'gap': 0.055, 'se': 0.005}, 'knn': {'gap': 0.01, 'se': 0.02}}, 0.03, True))
    expect.equal(first, s.call('classifier_bakeoff_decision', *({'forest': {'gap': 0.055, 'se': 0.005}, 'knn': {'gap': 0.01, 'se': 0.02}}, 0.03, True)), what="repeated project result")
