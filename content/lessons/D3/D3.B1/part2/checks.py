from qcheck import check, expect

@check("Project case 1", concept='ml.knn')
def case_1(s):
    s.expect_call('compare_classifiers', *({'knn': [0.61, 0.64], 'forest': [0.66, 0.67]}, [0.6, 0.62]), returns={'knn': {'gap': 0.015, 'se': 0.005}, 'forest': {'gap': 0.055, 'se': 0.005}}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.knn')
def invalid(s):
    expect.raises(ValueError, s.fn('compare_classifiers'), *({}, [0.6]))

@check("The public function is documented", category="quality", concept='ml.knn')
def documented(s):
    expect.true(s.has_docstring('compare_classifiers'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.knn')
def repeatable_visible(s):
    one=s.call('compare_classifiers', *({'knn': [0.61, 0.64], 'forest': [0.66, 0.67]}, [0.6, 0.62]))
    expect.equal(one,s.call('compare_classifiers', *({'knn': [0.61, 0.64], 'forest': [0.66, 0.67]}, [0.6, 0.62])),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.knn', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('compare_classifiers', *({'knn': [0.61, 0.64], 'forest': [0.66, 0.67]}, [0.6, 0.62]), returns={'knn': {'gap': 0.015, 'se': 0.005}, 'forest': {'gap': 0.055, 'se': 0.005}}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.knn', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('compare_classifiers', *({'knn': [0.61, 0.64], 'forest': [0.66, 0.67]}, [0.6, 0.62]))
    expect.equal(first, s.call('compare_classifiers', *({'knn': [0.61, 0.64], 'forest': [0.66, 0.67]}, [0.6, 0.62])), what="repeated project result")
