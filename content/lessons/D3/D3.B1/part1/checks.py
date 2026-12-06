from qcheck import check, expect

@check("Project case 1", concept='ml.knn')
def case_1(s):
    s.expect_call('watchlist_f2', *(8, 12, 2, 2.0), returns=0.6666666666666666, tol=1e-8)

@check("Project case 2", concept='ml.knn')
def case_2(s):
    s.expect_call('watchlist_f2', *(0, 0, 0), returns=0.0, tol=1e-8)

@check("Undefined project input", category="edge", concept='ml.knn')
def invalid(s):
    expect.raises(ValueError, s.fn('watchlist_f2'), *(1, 1, -1, 2.0))

@check("The public function is documented", category="quality", concept='ml.knn')
def documented(s):
    expect.true(s.has_docstring('watchlist_f2'),"Document the project contract.")

@check("Visible project evidence is repeatable", category="quality", concept='ml.knn')
def repeatable_visible(s):
    one=s.call('watchlist_f2', *(8, 12, 2, 2.0))
    expect.equal(one,s.call('watchlist_f2', *(8, 12, 2, 2.0)),what="repeat result")

@check("Hidden check", hidden=True, category="edge", concept='ml.knn', feedback="A hidden project case preserves the same point-in-time and evaluation contract while changing the scenario. Apply the business rule, not the visible example.")
def hidden_case(s):
    s.expect_call('watchlist_f2', *(0, 0, 0), returns=0.0, tol=1e-8)

@check("Hidden check", hidden=True, category="quality", concept='ml.knn', feedback="A hidden case checks repeatable output and the exact result contract. Validate inputs and return the specified evidence without mutation.")
def hidden_repeat(s):
    first=s.call('watchlist_f2', *(0, 0, 0))
    expect.equal(first, s.call('watchlist_f2', *(0, 0, 0)), what="repeated project result")
