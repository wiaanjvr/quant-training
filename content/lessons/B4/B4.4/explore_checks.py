from qcheck import check, expect


@check("fiscal_year changed to 2024")
def e1(s):
    expect.true(s.var("fiscal_year") == 2024, "Set fiscal_year = 2024 and run again.")


@check("p_without_ardm computed")
def e2(s):
    expect.close(s.var("p_without_ardm"), 0.8327, tol=0.001, what="p_without_ardm")


@check("p_one_sided computed")
def e3(s):
    expect.close(s.var("p_one_sided"), 0.2096, tol=0.001, what="p_one_sided")


@check("false_positive_rate is about 0.05")
def e4(s):
    value = s.var("false_positive_rate")
    expect.true(isinstance(value, float) and 0.035 < value < 0.065,
                "false_positive_rate should be the share of 2,000 null simulations with p below 0.05.")
