from qcheck import check, expect


@check("Hedge the rand")
def e1(s):
    expect.true(s.var("hedge") == {"ZAR": 1.0} or s.var("hedge") == {"ZAR": 1}, 'Set hedge = {"ZAR": 1.0} and run again.')


@check("Hedge the dollar instead")
def e2(s):
    expect.true(s.var("hedge") in ({"USD": 1.0}, {"USD": 1}), 'Set hedge = {"USD": 1.0} and run again.')


@check("A large rate shock")
def e3(s):
    expect.true(abs(float(s.var("shock")) - 0.03) < 1e-12, "Set shock = 0.03 and run again.")


@check("The rand's own volatility")
def e4(s):
    expect.true(abs(float(s.var("rand_vol")) - 0.1368) < 0.002,
                "rand_vol should be the annual volatility of the rand's daily move against sterling, over the family's window.")
