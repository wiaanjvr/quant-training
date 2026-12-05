from qcheck import check, expect


@check("A trust with more weight on growth")
def e1(s):
    expect.true(abs(float(s.var("growth_weight")) - 0.85) < 1e-12
                and abs(float(s.var("income_weight")) - 0.15) < 1e-12,
                "Set growth_weight = 0.85 and income_weight = 0.15.")


@check("One standard error of expected-return uncertainty")
def e2(s):
    expect.true(abs(float(s.var("kappa")) - 1.0) < 1e-12
                and abs(float(s.var("growth_weight")) - 0.60) < 1e-12,
                "Set kappa = 1.0, with growth_weight and income_weight back to 0.60 and 0.40.")


@check("A higher hard income goal")
def e3(s):
    expect.true(abs(float(s.var("income_floor")) - 0.035) < 1e-12
                and abs(float(s.var("kappa"))) < 1e-12,
                "Set income_floor = 0.035 with kappa back to 0.0.")


@check("The short horizon prices one-off costs more strongly")
def e4(s):
    expect.true(abs(float(s.var("horizon")) - 1.0) < 1e-12
                and abs(float(s.var("growth_weight")) - 0.45) < 1e-12
                and abs(float(s.var("income_weight")) - 0.55) < 1e-12,
                "Set horizon = 1.0, growth_weight = 0.45 and income_weight = 0.55, with income_floor = 0.025.")
