from qcheck import check, expect

@check("Project case 1", concept='ml.design_matrix')
def case_1(s):
    s.expect_call('dividend_warning_decision', *(0.78, 0.65, 0.03, 8), returns={'decision': 'adviser_review', 'use': 'Research support for a watch list, not autonomous client advice.', 'limitations': 'The time-ordered history is not proof of a future dividend outcome; base rates, costs and company circumstances can change.'}, tol=1e-8)

@check("Project case 2", concept='ml.design_matrix')
def case_2(s):
    s.expect_call('dividend_warning_decision', *(0.68, 0.67, 0.08, 10), returns={'decision': 'analyst_rule', 'use': 'Research support for a watch list, not autonomous client advice.', 'limitations': 'The time-ordered history is not proof of a future dividend outcome; base rates, costs and company circumstances can change.'}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.design_matrix')
def invalid(s):
    expect.raises(ValueError, s.fn('dividend_warning_decision'), *(0.7, 0.6, -0.1, 3))

@check("The public function is documented", category="quality", concept='ml.design_matrix')
def documented(s):
    expect.true(s.has_docstring('dividend_warning_decision'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.design_matrix')
def repeatable_visible(s):
    one=s.call('dividend_warning_decision', *(0.78, 0.65, 0.03, 8))
    expect.equal(one,s.call('dividend_warning_decision', *(0.78, 0.65, 0.03, 8)),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.design_matrix', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('dividend_warning_decision', *(0.68, 0.67, 0.08, 10), returns={'decision': 'analyst_rule', 'use': 'Research support for a watch list, not autonomous client advice.', 'limitations': 'The time-ordered history is not proof of a future dividend outcome; base rates, costs and company circumstances can change.'}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.design_matrix', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('dividend_warning_decision', *(0.68, 0.67, 0.08, 10))
    expect.equal(first, s.call('dividend_warning_decision', *(0.68, 0.67, 0.08, 10)), what="repeated project result")
