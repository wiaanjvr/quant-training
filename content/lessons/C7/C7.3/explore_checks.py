from qcheck import check, expect


@check("day moved to the end of 2023")
def e1(s):
    expect.true(s.var("day") == "2023-12-29", 'Set day = "2023-12-29" and run again.')


@check("forward_jump computed")
def e2(s):
    expect.close(s.var("forward_jump"), -0.00423286, tol=1e-6, what="forward_jump")


@check("currency set to EUR")
def e3(s):
    expect.true(s.var("currency") == "EUR", 'Set currency = "EUR" and run again.')


@check("rand_5y5y computed")
def e4(s):
    expect.close(s.var("rand_5y5y"), 0.0993494, tol=1e-5, what="rand_5y5y")
