from qcheck import check, expect


@check("At 95%")
def e1(s):
    expect.true(abs(float(s.var("confidence")) - 0.95) < 1e-12 and int(s.var("horizon")) == 1,
                "Set confidence = 0.95, with horizon = 1, and run again.")


@check("The last year only")
def e2(s):
    expect.true(str(s.var("start")) == "2025-10-31" and abs(float(s.var("confidence")) - 0.99) < 1e-12,
                'Set start = "2025-10-31" with confidence = 0.99 and run again.')


@check("Days beyond the normal model's 99% VaR")
def e3(s):
    expect.true(int(s.var("days_beyond")) == 11, "days_beyond should count the days (in the full window) on which the "
                "portfolio lost more than its 1-day 99% parametric VaR.")


@check("A month")
def e4(s):
    expect.true(int(s.var("horizon")) == 21, "Set horizon = 21 and run again.")
