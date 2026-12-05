from qcheck import check, expect

@check("The recall calculation is exact", concept="prod.online_evals", feedback="Validate the values, calculate their arithmetic mean and return the minimum and maximum separately.")
def exact(s):
    got = s.call("review_e5_4_prod_online_evals", [0.2,0.4,0.6])
    expect.close(got["mean"],0.4,kind="closed_form",what="mean")
    expect.close(got["minimum"],0.2,kind="closed_form",what="minimum")
    expect.close(got["maximum"],0.6,kind="closed_form",what="maximum")
    expect.true(got["reviewed"] is True,"A completed review must set reviewed to True.")

@check("Empty input is rejected", category="edge", concept="prod.online_evals", feedback="A recall has no mean for an empty list, so reject it rather than inventing a result.")
def empty(s):
    expect.raises(ValueError,s.fn("review_e5_4_prod_online_evals"),[])

@check("Invalid input is rejected", category="edge", concept="prod.online_evals", feedback="Reject strings and non-finite numbers before the review calculation.")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e5_4_prod_online_evals"),[1,float("nan")])
