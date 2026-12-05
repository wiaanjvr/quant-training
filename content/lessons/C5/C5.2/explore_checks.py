from qcheck import check, expect


@check("HAEF assumed to earn more")
def e1(s):
    move = dict(s.var("shift")).get("HAEF", 0.0)
    expect.true(move >= 0.0164 and s.var("long_only") is True, 'Set shift = {"HAEF": 0.0165} with long_only = True.')


@check("MWEF in the universe, nudged up")
def e2(s):
    funds = list(s.var("funds"))
    expect.true("MWEF" in funds and dict(s.var("shift")).get("MWEF", 0.0) >= 0.004,
                'Add "MWEF" to funds and set shift = {"MWEF": 0.004}.')


@check("Short positions allowed")
def e3(s):
    expect.true(s.var("long_only") is False, "Set long_only = False.")


@check("The minimum-variance portfolio's Sharpe ratio")
def e4(s):
    expect.close(float(s.var("minvar_sharpe")), 0.3214, tol=0.002, what="minvar_sharpe")
