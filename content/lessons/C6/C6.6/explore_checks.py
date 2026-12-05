from qcheck import check, expect


@check("The model's covariance")
def e1(s):
    expect.true(s.var("use_model") is True, "Set use_model = True and run again.")


@check("A bump measures the marginal")
def e2(s):
    expect.true(s.var("bump") == "HLD", 'Set bump = "HLD" and run again.')


@check("Stress days only")
def e3(s):
    expect.true(s.var("days") == "stress", 'Set days = "stress" and run again.')


@check("A switch into the bond fund")
def e4(s):
    expect.true(sorted(s.var("sell") or []) == ["CRA", "HLD"], 'Set sell = ["CRA", "HLD"] and run again.')
