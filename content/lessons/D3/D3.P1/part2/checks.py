from qcheck import check, expect

@check("Project case 1", concept='ml.problem_framing')
def case_1(s):
    s.expect_call('quality_tier_metrics', *(['A', 'B', 'C'], ['A', 'C', 'C'], [0.8, 0.6, 0.9]), returns={'accuracy': 0.6666666666666666, 'brier': 0.136666666667, 'rare_class_recall': 0.0}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.problem_framing')
def invalid(s):
    expect.raises(ValueError, s.fn('quality_tier_metrics'), *([], [], []))

@check("The public function is documented", category="quality", concept='ml.problem_framing')
def documented(s):
    expect.true(s.has_docstring('quality_tier_metrics'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.problem_framing')
def repeatable_visible(s):
    one=s.call('quality_tier_metrics', *(['A', 'B', 'C'], ['A', 'C', 'C'], [0.8, 0.6, 0.9]))
    expect.equal(one,s.call('quality_tier_metrics', *(['A', 'B', 'C'], ['A', 'C', 'C'], [0.8, 0.6, 0.9])),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.problem_framing', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('quality_tier_metrics', *(['A', 'B', 'C'], ['A', 'C', 'C'], [0.8, 0.6, 0.9]), returns={'accuracy': 0.6666666666666666, 'brier': 0.136666666667, 'rare_class_recall': 0.0}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.problem_framing', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('quality_tier_metrics', *(['A', 'B', 'C'], ['A', 'C', 'C'], [0.8, 0.6, 0.9]))
    expect.equal(first, s.call('quality_tier_metrics', *(['A', 'B', 'C'], ['A', 'C', 'C'], [0.8, 0.6, 0.9])), what="repeated project result")
