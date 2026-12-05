from qcheck import check, expect


@check("Buy and hold")
def e1(s):
    expect.true(s.var("rebalance") == "never" and s.var("base") == "EUR", 'Set rebalance = "never" (with base = "EUR").')


@check("The model in dollars")
def e2(s):
    expect.true(s.var("base") == "USD" and s.var("rebalance") == "monthly", 'Set base = "USD", with rebalance = "monthly".')


@check("naive_sum computed")
def e3(s):
    expect.true(s.var("base") == "EUR" and s.var("rebalance") == "monthly", "Use the euro, monthly-rebalanced portfolio.")
    expect.close(s.var("naive_sum"), 0.064143, tol=1e-5, what="naive_sum")


@check("mwei_max_weight computed")
def e4(s):
    expect.close(s.var("mwei_max_weight"), 0.568123, tol=1e-5, what="mwei_max_weight")
