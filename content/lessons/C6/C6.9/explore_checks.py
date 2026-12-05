from qcheck import check, expect


@check("The rate shock")
def e1(s):
    expect.true(s.var("scenario") == "rate_shock", 'Set scenario = "rate_shock" and run again.')


@check("A year instead of a quarter")
def e2(s):
    expect.true(int(s.var("horizon")) == 252, "Set horizon = 252 and run again.")


@check("Stressed correlations")
def e3(s):
    expect.true(s.var("stressed") is True, "Set stressed = True and run again.")


@check("A crash without sterling's fall")
def e4(s):
    crash = s.var("crash")
    expect.true(isinstance(crash, dict) and abs(float(crash.get("sterling", -1))) < 1e-12 and abs(float(crash.get("equity", 0)) + 0.35) < 1e-12,
                'Set crash["sterling"] to 0.0, keeping the other moves, and run again.')
