from qcheck import check, expect


@check("The Cautious model")
def e1(s):
    expect.true(s.var("model") == "cautious", 'Set model = "cautious" and run again.')


@check("No drift")
def e2(s):
    expect.true(s.var("model") == "growth" and s.var("mu") is not None and float(s.var("mu")) == 0.0,
                'With model = "growth", set mu = 0.0 and run again.')


@check("The gain needed to recover")
def e3(s):
    expect.close(float(s.var("recovery_gain")), 0.223931, tol=5e-4, what="recovery_gain")


@check("Ten years")
def e4(s):
    expect.true(int(s.var("years")) == 10, "Set years = 10 and run again.")
