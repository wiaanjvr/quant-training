from qcheck import check, expect

@check("Project case 1", concept='ml.problem_framing')
def case_1(s):
    s.expect_call('evaluate_folds', *([0.71, 0.74, 0.69], [0.7, 0.71, 0.7]), returns={'mean_gap': 0.01, 'se': 0.011547005384, 'beats_baseline': False}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.problem_framing')
def invalid(s):
    expect.raises(ValueError, s.fn('evaluate_folds'), *([0.7], [0.7]))

@check("The public function is documented", category="quality", concept='ml.problem_framing')
def documented(s):
    expect.true(s.has_docstring('evaluate_folds'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.problem_framing')
def repeatable_visible(s):
    one=s.call('evaluate_folds', *([0.71, 0.74, 0.69], [0.7, 0.71, 0.7]))
    expect.equal(one,s.call('evaluate_folds', *([0.71, 0.74, 0.69], [0.7, 0.71, 0.7])),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.problem_framing', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('evaluate_folds', *([0.71, 0.74, 0.69], [0.7, 0.71, 0.7]), returns={'mean_gap': 0.01, 'se': 0.011547005384, 'beats_baseline': False}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.problem_framing', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('evaluate_folds', *([0.71, 0.74, 0.69], [0.7, 0.71, 0.7]))
    expect.equal(first, s.call('evaluate_folds', *([0.71, 0.74, 0.69], [0.7, 0.71, 0.7])), what="repeated project result")
