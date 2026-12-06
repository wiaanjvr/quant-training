from qcheck import check, expect

@check("Project case 1", concept='ml.design_matrix')
def case_1(s):
    s.expect_call('dividend_design_row', *(1.1, 2.5, 0.7, 'Utilities', 'Industrial'), returns={'features': [1.0, 1.1, 2.5, 0.7, 1.0], 'sector': 'Utilities', 'reference_sector': 'Industrial'}, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.design_matrix')
def invalid(s):
    expect.raises(ValueError, s.fn('dividend_design_row'), *(1.0, 2.0, 0.5, 'Industrial', 'Industrial'))

@check("The public function is documented", category="quality", concept='ml.design_matrix')
def documented(s):
    expect.true(s.has_docstring('dividend_design_row'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.design_matrix')
def repeatable_visible(s):
    one=s.call('dividend_design_row', *(1.1, 2.5, 0.7, 'Utilities', 'Industrial'))
    expect.equal(one,s.call('dividend_design_row', *(1.1, 2.5, 0.7, 'Utilities', 'Industrial')),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.design_matrix', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('dividend_design_row', *(1.1, 2.5, 0.7, 'Utilities', 'Industrial'), returns={'features': [1.0, 1.1, 2.5, 0.7, 1.0], 'sector': 'Utilities', 'reference_sector': 'Industrial'}, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.design_matrix', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('dividend_design_row', *(1.1, 2.5, 0.7, 'Utilities', 'Industrial'))
    expect.equal(first, s.call('dividend_design_row', *(1.1, 2.5, 0.7, 'Utilities', 'Industrial')), what="repeated project result")
