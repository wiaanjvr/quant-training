from qcheck import check, expect


@check("A very high risk aversion")
def e1(s):
    expect.true(float(s.var("delta")) >= 100 and s.var("long_only") is True, "Set delta = 1000 (keep long_only = True).")


@check("Short positions allowed")
def e2(s):
    expect.true(s.var("long_only") is False, "Set long_only = False.")


@check("A ceiling the mandate cannot meet")
def e3(s):
    expect.true(float(s.var("max_vol")) < 0.0408 and s.var("long_only") is True and float(s.var("cap")) == 0.6,
                "Set max_vol = 0.04 with long_only = True and cap = 0.6.")


@check("The ceiling's risk aversion")
def e4(s):
    expect.close(float(s.var("implied_delta")), 3.1609, tol=0.01, what="implied_delta")
