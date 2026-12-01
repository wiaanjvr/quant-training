from qcheck import check, expect


@check("n changed to 252")
def e1(s):
    expect.true(s.var("n") == 252, "Set n = 252 and run again.")


@check("ddof0_ratio is about 0.8")
def e2(s):
    ratio = s.var("ddof0_ratio")
    expect.true(isinstance(ratio, float) and 0.74 < ratio < 0.86,
                "ddof0_ratio should be the average ddof=0 variance of samples of 5 days divided by the population variance.")


@check("survivor_average computed")
def e3(s):
    value = s.var("survivor_average")
    expect.true(isinstance(value, float) and 0.002 < value < 0.008,
                "survivor_average should be the average active return of the surviving funds' years.")


@check("no_closure_average computed")
def e4(s):
    value = s.var("no_closure_average")
    expect.true(isinstance(value, float) and -0.0135 < value < -0.0065,
                "no_closure_average should be the survivors' average when the closure limit can never be reached.")
