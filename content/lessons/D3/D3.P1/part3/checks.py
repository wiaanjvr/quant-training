from qcheck import check, expect

@check("Project case 1", concept='ml.problem_framing')
def case_1(s):
    s.expect_call('quality_project_decision', *(0.74, 0.65, 0.03, []), returns={'decision': 'pilot_review_filter', 'reason': 'The time-grouped evidence exceeds a naive tier rule without a detected low-recall group.', 'limitations': 'Historical tier performance is not proof of future quality or return; analyst review, regime change and missing filings remain material.'}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.problem_framing')
def invalid(s):
    expect.raises(ValueError, s.fn('quality_project_decision'), *(0.7, 0.6, -0.1, []))

@check("The public function is documented", category="quality", concept='ml.problem_framing')
def documented(s):
    expect.true(s.has_docstring('quality_project_decision'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.problem_framing')
def repeatable_visible(s):
    one=s.call('quality_project_decision', *(0.74, 0.65, 0.03, []))
    expect.equal(one,s.call('quality_project_decision', *(0.74, 0.65, 0.03, [])),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.problem_framing', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('quality_project_decision', *(0.74, 0.65, 0.03, []), returns={'decision': 'pilot_review_filter', 'reason': 'The time-grouped evidence exceeds a naive tier rule without a detected low-recall group.', 'limitations': 'Historical tier performance is not proof of future quality or return; analyst review, regime change and missing filings remain material.'}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.problem_framing', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('quality_project_decision', *(0.74, 0.65, 0.03, []))
    expect.equal(first, s.call('quality_project_decision', *(0.74, 0.65, 0.03, [])), what="repeated project result")
