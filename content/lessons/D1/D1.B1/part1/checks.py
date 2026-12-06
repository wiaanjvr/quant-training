from qcheck import check, expect

@check("Project case 1", concept='ml.problem_framing')
def case_1(s):
    s.expect_call('audit_features', *([{'name': 'margin', 'available_on': '2024-06-30', 'scope': 'point_in_time'}, {'name': 'announcement_result', 'available_on': '2024-08-02', 'scope': 'post_target'}], '2024-07-01'), returns={'leaked': ['announcement_result'], 'usable': ['margin'], 'leakage_found': True}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.problem_framing')
def invalid(s):
    expect.raises(ValueError, s.fn('audit_features'), *([], '2024-01-01'))

@check("The public function is documented", category="quality", concept='ml.problem_framing')
def documented(s):
    expect.true(s.has_docstring('audit_features'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.problem_framing')
def repeatable_visible(s):
    one=s.call('audit_features', *([{'name': 'margin', 'available_on': '2024-06-30', 'scope': 'point_in_time'}, {'name': 'announcement_result', 'available_on': '2024-08-02', 'scope': 'post_target'}], '2024-07-01'))
    expect.equal(one,s.call('audit_features', *([{'name': 'margin', 'available_on': '2024-06-30', 'scope': 'point_in_time'}, {'name': 'announcement_result', 'available_on': '2024-08-02', 'scope': 'post_target'}], '2024-07-01')),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.problem_framing', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('audit_features', *([{'name': 'margin', 'available_on': '2024-06-30', 'scope': 'point_in_time'}, {'name': 'announcement_result', 'available_on': '2024-08-02', 'scope': 'post_target'}], '2024-07-01'), returns={'leaked': ['announcement_result'], 'usable': ['margin'], 'leakage_found': True}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.problem_framing', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('audit_features', *([{'name': 'margin', 'available_on': '2024-06-30', 'scope': 'point_in_time'}, {'name': 'announcement_result', 'available_on': '2024-08-02', 'scope': 'post_target'}], '2024-07-01'))
    expect.equal(first, s.call('audit_features', *([{'name': 'margin', 'available_on': '2024-06-30', 'scope': 'point_in_time'}, {'name': 'announcement_result', 'available_on': '2024-08-02', 'scope': 'post_target'}], '2024-07-01')), what="repeated project result")
