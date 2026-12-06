from qcheck import check, expect

@check("Project case 1", concept='ml.problem_framing')
def case_1(s):
    s.expect_call('vendor_decision', *(False, 0.03, 0.01, 0.02), returns={'decision': 'research_only', 'limitations': 'The repaired historical score is not proof of future performance; leakage controls, calibration, costs and regime change still require review.'}, tol=1e-8)

@check("Project case 2", concept='ml.problem_framing')
def case_2(s):
    s.expect_call('vendor_decision', *(False, 0.04, 0.01, 0.01), returns={'decision': 'research_only', 'limitations': 'The repaired historical score is not proof of future performance; leakage controls, calibration, costs and regime change still require review.'}, tol=1e-8)

@check("Project case 3", concept='ml.problem_framing')
def case_3(s):
    s.expect_call('vendor_decision', *(True, 0.1, 0.01, 0.01), returns={'decision': 'reject', 'limitations': 'The repaired historical score is not proof of future performance; leakage controls, calibration, costs and regime change still require review.'}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.problem_framing')
def invalid(s):
    expect.raises(ValueError, s.fn('vendor_decision'), *(False, 0.1, -0.1, 0.1))

@check("The public function is documented", category="quality", concept='ml.problem_framing')
def documented(s):
    expect.true(s.has_docstring('vendor_decision'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.problem_framing')
def repeatable_visible(s):
    one=s.call('vendor_decision', *(False, 0.03, 0.01, 0.02))
    expect.equal(one,s.call('vendor_decision', *(False, 0.03, 0.01, 0.02)),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.problem_framing', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('vendor_decision', *(True, 0.1, 0.01, 0.01), returns={'decision': 'reject', 'limitations': 'The repaired historical score is not proof of future performance; leakage controls, calibration, costs and regime change still require review.'}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.problem_framing', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('vendor_decision', *(True, 0.1, 0.01, 0.01))
    expect.equal(first, s.call('vendor_decision', *(True, 0.1, 0.01, 0.01)), what="repeated project result")
