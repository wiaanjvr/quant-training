from qcheck import check, expect


@check("A tax-blind plan")
def e1(s):
    expect.true(float(s.var("tax_rate")) == 0 and float(s.var("horizon")) == 1 and s.var("crisis") is False
                and s.var("max_turnover") is None, "Set tax_rate = 0, keeping horizon = 1, max_turnover = None and crisis = False.")


@check("A three-year horizon")
def e2(s):
    expect.true(float(s.var("horizon")) == 3 and abs(float(s.var("tax_rate")) - 0.2) < 1e-12 and s.var("max_turnover") is None,
                "Set horizon = 3 with tax_rate = 0.20 and max_turnover = None.")


@check("A turnover limit the mandate cannot live with")
def e3(s):
    limit = s.var("max_turnover")
    expect.true(limit is not None and float(limit) <= 0.1 + 1e-12, "Set max_turnover = 0.1.")


@check("Crisis spreads")
def e4(s):
    expect.true(s.var("crisis") is True and abs(float(s.var("tax_rate")) - 0.2) < 1e-12 and float(s.var("horizon")) == 1
                and s.var("max_turnover") is None, "Set crisis = True with tax_rate = 0.20, horizon = 1 and max_turnover = None.")
