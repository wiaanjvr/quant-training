from qcheck import check, expect


@check("Only the last year")
def e1(s):
    expect.true(str(s.var("start")) == "2025-10-31" and s.var("use_risk_free") is True,
                'Set start = "2025-10-31", with use_risk_free = True.')


@check("Without the risk-free rate")
def e2(s):
    expect.true(s.var("use_risk_free") is False and str(s.var("start")) == "2023-11-02",
                'Set use_risk_free = False, with start = "2023-11-02".')


@check("se_independent computed")
def e3(s):
    expect.close(s.var("se_independent"), 0.802839, tol=2e-3, what="se_independent")


@check("years_needed computed")
def e4(s):
    value = float(s.var("years_needed"))
    expect.true(900 < value < 1300, f"years_needed should be roughly 1,100 years; it is {value:,.0f}.")
