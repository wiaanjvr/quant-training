from qcheck import check, expect

@check("Project case 1", concept='ml.problem_framing')
def case_1(s):
    s.expect_call('quality_feature_contract', *(1.5, 0.12, 2.1, '2024-06-30', '2024-07-15'), returns={'features': {'debt_equity': 1.5, 'roe': 0.12, 'payout_cover': 2.1}, 'as_of': '2024-07-15'}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.problem_framing')
def invalid(s):
    expect.raises(ValueError, s.fn('quality_feature_contract'), *(1.0, 0.1, 2.0, '2024-08-01', '2024-07-15'))

@check("The public function is documented", category="quality", concept='ml.problem_framing')
def documented(s):
    expect.true(s.has_docstring('quality_feature_contract'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.problem_framing')
def repeatable_visible(s):
    one=s.call('quality_feature_contract', *(1.5, 0.12, 2.1, '2024-06-30', '2024-07-15'))
    expect.equal(one,s.call('quality_feature_contract', *(1.5, 0.12, 2.1, '2024-06-30', '2024-07-15')),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.problem_framing', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('quality_feature_contract', *(1.5, 0.12, 2.1, '2024-06-30', '2024-07-15'), returns={'features': {'debt_equity': 1.5, 'roe': 0.12, 'payout_cover': 2.1}, 'as_of': '2024-07-15'}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.problem_framing', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('quality_feature_contract', *(1.5, 0.12, 2.1, '2024-06-30', '2024-07-15'))
    expect.equal(first, s.call('quality_feature_contract', *(1.5, 0.12, 2.1, '2024-06-30', '2024-07-15')), what="repeated project result")
